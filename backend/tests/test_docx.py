import io
import json

from docx import Document
from fastapi.testclient import TestClient

from app.main import app

BODY = ("Furthermore, it is important to note that artificial intelligence plays a crucial role in modern "
        "healthcare, and the ")
TAIL = (" platform helps clinicians identify patterns quickly. Moreover, the system has the potential "
        "to significantly improve patient outcomes.")


def _make_docx() -> bytes:
    doc = Document()
    doc.add_heading("Short title", level=1)
    p = doc.add_paragraph(BODY)
    bold = p.add_run("Acme Vision")
    bold.bold = True
    p.add_run(TAIL)
    table = doc.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Moreover, it is important to note that robust tooling is crucial for teams."
    doc.sections[0].header.paragraphs[0].text = "Furthermore, this header utilizes a comprehensive layout."
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _post(client, data: bytes, name="report.docx", **form):
    return client.post("/v1/humanize/file", files={"file": (name, data)},
                       data={"seed": "11", "intensity": "100", **form})


def test_docx_rewritten_in_place_with_formatting():
    with TestClient(app) as client:
        res = _post(client, _make_docx())
        assert res.status_code == 200, res.text
        assert 'filename="report-humanized.docx"' in res.headers["content-disposition"]
        stats = json.loads(res.headers["x-humanize-stats"])
        assert stats["seed"] == 11 and stats["paragraphs_rewritten"] == 3 and stats["changes"] > 0

        doc = Document(io.BytesIO(res.content))
        assert doc.paragraphs[0].text == "Short title"          # too short: untouched
        body = doc.paragraphs[1]
        assert body.text != BODY + "Acme Vision" + TAIL
        bold_runs = [r.text for r in body.runs if r.bold]
        assert bold_runs == ["Acme Vision"]                       # formatting stays on the same words
        assert "it is important to note" not in doc.tables[0].cell(0, 0).text.lower()
        assert not doc.sections[0].header.paragraphs[0].text.startswith("Furthermore")


def test_docx_same_seed_same_file_text():
    with TestClient(app) as client:
        a = Document(io.BytesIO(_post(client, _make_docx()).content))
        b = Document(io.BytesIO(_post(client, _make_docx()).content))
        assert [p.text for p in a.paragraphs] == [p.text for p in b.paragraphs]


def test_docx_rejects_bad_input():
    with TestClient(app) as client:
        assert _post(client, b"hello", name="notes.txt").status_code == 415
        assert _post(client, b"not a zip", name="x.docx").status_code == 422
        assert _post(client, b"PK\x03\x04garbage", name="x.docx").status_code == 422
        assert _post(client, _make_docx(), protected_terms="nope").status_code == 422


def test_docx_json_response_has_review_pairs():
    import base64
    with TestClient(app) as client:
        res = _post(client, _make_docx(), response="json")
        assert res.status_code == 200
        body = res.json()
        assert body["filename"] == "report-humanized.docx"
        statuses = [p["status"] for p in body["paragraphs"]]
        assert statuses[0] == "short" and statuses.count("rewritten") == 3
        first = body["paragraphs"][1]
        assert first["original"] != first["humanized"]
        doc = Document(io.BytesIO(base64.b64decode(body["file_base64"])))
        assert doc.paragraphs[1].text == first["humanized"]
