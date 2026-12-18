import base64
import json
import os
import random
import re
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError

from .docx_processor import humanize_docx
from .engine import HumanizeOptions, StageFlags, humanize
from .engine.nlp import warm_up
from .schemas import ChangeOut, HumanizeRequest, HumanizeResponse, Stages

MAX_FILE_BYTES = 15 * 1024 * 1024
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@asynccontextmanager
async def lifespan(_: FastAPI):
    warm_up()  # load spaCy + WordNet before the first request
    yield


app = FastAPI(title="Humanize API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "X-Humanize-Stats"],
)


@app.get("/v1/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/v1/humanize", response_model=HumanizeResponse)
def humanize_text(req: HumanizeRequest) -> HumanizeResponse:
    # Sync handler: FastAPI runs it in a worker thread, so CPU-bound NLP
    # doesn't block the event loop.
    result = humanize(
        req.text,
        HumanizeOptions(
            intensity=req.intensity,
            style=req.style,
            seed=req.seed,
            protected_terms=req.protected_terms,
            stages=StageFlags(**req.stages.model_dump()),
        ),
    )
    return HumanizeResponse(
        text=result.text,
        seed=result.seed,
        changes=[ChangeOut(stage=c.stage, before=c.before, after=c.after) for c in result.changes],
        words_in=result.words_in,
        words_out=result.words_out,
        elapsed_ms=result.elapsed_ms,
    )


@app.post("/v1/humanize/file")
def humanize_file(
    file: Annotated[UploadFile, File(description=".docx document, up to 15 MB")],
    intensity: Annotated[int, Form(ge=0, le=100)] = 60,
    style: Annotated[Literal["academic", "conversational", "casual", "technical"], Form()] = "academic",
    seed: Annotated[int | None, Form(ge=0)] = None,
    protected_terms: Annotated[str, Form(description="JSON array of strings")] = "[]",
    stages: Annotated[str, Form(description='JSON object, e.g. {"synonyms": false}')] = "{}",
    response: Annotated[Literal["file", "json"], Form()] = "file",
) -> Response:
    """Rewrite a Word document in place.

    `response=file` (default) returns the .docx, with run statistics in the
    `X-Humanize-Stats` header. `response=json` returns the statistics, each
    paragraph's original and rewritten text (for a review screen), and the
    .docx as base64.
    """
    name = file.filename or "document.docx"
    if not name.lower().endswith(".docx"):
        raise HTTPException(415, "Only .docx files are supported.")
    data = file.file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(413, "File is larger than 15 MB.")
    if not data.startswith(b"PK"):
        raise HTTPException(422, "This doesn't look like a valid .docx file.")

    try:
        terms = json.loads(protected_terms)
        flags = Stages(**json.loads(stages))
        if not isinstance(terms, list) or not all(isinstance(t, str) for t in terms):
            raise ValueError
    except (ValueError, ValidationError):
        raise HTTPException(422, "protected_terms must be a JSON array of strings and stages a JSON object.")

    used_seed = seed if seed is not None else random.randrange(2**31)
    opts = HumanizeOptions(intensity=intensity, style=style, protected_terms=terms,
                           stages=StageFlags(**flags.model_dump()))
    try:
        result = humanize_docx(data, opts, used_seed)
    except Exception:  # corrupt zip, not a Word document, etc.
        raise HTTPException(422, "Couldn't read this .docx file.")

    stem = re.sub(r"[^\w.-]+", "_", name[:-5]) or "document"
    stats = {
        "seed": result.seed,
        "paragraphs_total": result.paragraphs_total,
        "paragraphs_rewritten": result.paragraphs_rewritten,
        "paragraphs_skipped": result.paragraphs_skipped,
        "words_in": result.words_in,
        "words_out": result.words_out,
        "changes": len(result.changes),
    }
    filename = f"{stem}-humanized.docx"
    if response == "json":
        return JSONResponse({
            "filename": filename,
            "stats": stats,
            "paragraphs": [asdict(p) for p in result.paragraphs],
            "file_base64": base64.b64encode(result.data).decode(),
        })
    return Response(
        content=result.data,
        media_type=DOCX_MIME,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Humanize-Stats": json.dumps(stats),
        },
    )
