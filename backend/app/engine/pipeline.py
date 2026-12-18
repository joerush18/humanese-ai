"""The humanizer pipeline: mask -> rewrite stages (line by line) -> tidy -> unmask."""

import random
import re
import time
from dataclasses import dataclass, field

from .context import Change, Context, Style
from .masking import Masker
from .nlp import get_nlp
from .stages import contractions, phrases, rhythm, synonyms, tidy, transitions


@dataclass
class StageFlags:
    phrases: bool = True
    transitions: bool = True
    contractions: bool = True
    synonyms: bool = True
    rhythm: bool = True


@dataclass
class HumanizeOptions:
    intensity: int = 60                 # 0 – 100
    style: Style = "academic"
    seed: int | None = None             # same seed + same input = same output
    protected_terms: list[str] = field(default_factory=list)
    stages: StageFlags = field(default_factory=StageFlags)


@dataclass
class HumanizeResult:
    text: str
    seed: int
    changes: list[Change]
    words_in: int
    words_out: int
    elapsed_ms: float


def _words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def _rewrite_line(line: str, ctx: Context, flags: StageFlags, nlp) -> str:
    indent = line[: len(line) - len(line.lstrip())]
    body = line.strip()
    if not re.search(r"[A-Za-z]{2}", body):
        return line
    if flags.phrases:
        body = phrases.run(body, ctx)
    if flags.transitions:
        body = transitions.run(body, ctx)
    if flags.contractions:
        body = contractions.run(body, ctx)
    body = tidy.run(body)
    if flags.synonyms:
        body = synonyms.run(body, ctx, nlp)
    if flags.rhythm:
        body = rhythm.run(body, ctx, nlp)
    return indent + tidy.run(body)


def humanize(text: str, options: HumanizeOptions | None = None) -> HumanizeResult:
    opts = options or HumanizeOptions()
    started = time.perf_counter()
    seed = opts.seed if opts.seed is not None else random.randrange(2**31)
    ctx = Context(rng=random.Random(seed), intensity=max(0, min(100, opts.intensity)) / 100, style=opts.style)
    nlp = get_nlp()

    masker = Masker(opts.protected_terms)
    masked = masker.mask(text)
    # Split on newlines but keep them, so paragraphs and lists survive untouched.
    parts = re.split(r"(\n)", masked)
    rewritten = "".join(p if p == "\n" else _rewrite_line(p, ctx, opts.stages, nlp) for p in parts)
    out = masker.unmask(rewritten)

    # Changes were recorded on masked text; show the real content to the user.
    changes = [Change(c.stage, masker.unmask(c.before), masker.unmask(c.after)) for c in ctx.changes]
    return HumanizeResult(
        text=out,
        seed=seed,
        changes=changes,
        words_in=_words(text),
        words_out=_words(out),
        elapsed_ms=round((time.perf_counter() - started) * 1000, 1),
    )
