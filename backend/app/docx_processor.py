"""Humanize a .docx in place, keeping run-level formatting.

Each paragraph is rewritten as a whole (the NLP stages need full sentences).
Runs whose formatting differs from the paragraph's dominant formatting (bold
terms, italic titles, coloured words...) are passed as protected terms, so their
text comes back verbatim and can be re-attached to a copy of the original run.

Paragraphs we can't rebuild safely (fields, images, footnote marks, hyperlinks,
tracked changes) are left untouched and counted as skipped.
"""

import copy
import io
from dataclasses import dataclass, field

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from lxml import etree

from .engine import HumanizeOptions, humanize
from .engine.context import Change

# Paragraph children we understand; anything else (hyperlink, ins/del, fields, sdt...) -> skip.
_SAFE_PARAGRAPH_CHILDREN = {qn("w:pPr"), qn("w:r"), qn("w:bookmarkStart"), qn("w:bookmarkEnd"), qn("w:proofErr")}
_SAFE_RUN_CHILDREN = {qn("w:rPr"), qn("w:t"), qn("w:tab"), qn("w:br"), qn("w:lastRenderedPageBreak")}
_MIN_WORDS = 3


@dataclass
class DocxResult:
    data: bytes
    seed: int
    paragraphs_total: int = 0
    paragraphs_rewritten: int = 0
    paragraphs_skipped: int = 0
    words_in: int = 0
    words_out: int = 0
    changes: list[Change] = field(default_factory=list)
    paragraphs: list["ParagraphRecord"] = field(default_factory=list)


@dataclass
class ParagraphRecord:
    original: str
    humanized: str
    status: str         # "rewritten" | "short" (kept as-is) | "skipped" (fields, links, images...)


@dataclass
class _Segment:
    key: bytes          # serialized run properties: identical key == identical formatting
    text: str
    run: Run


def _iter_paragraphs(doc):
    def walk(container):
        for block in container.iter_inner_content():
            if isinstance(block, Paragraph):
                yield block
            elif isinstance(block, Table):
                for row in block.rows:
                    for cell in row.cells:
                        yield from walk(cell)

    yield from walk(doc)
    for section in doc.sections:
        for part in (section.header, section.footer):
            if not part.is_linked_to_previous:
                yield from walk(part)


def _is_safe(p: Paragraph) -> bool:
    if any(child.tag not in _SAFE_PARAGRAPH_CHILDREN for child in p._p):
        return False
    return all(child.tag in _SAFE_RUN_CHILDREN for r in p._p.findall(qn("w:r")) for child in r)


def _segments(p: Paragraph) -> list[_Segment]:
    segs: list[_Segment] = []
    for run in p.runs:
        rpr = run._r.rPr
        key = etree.tostring(rpr) if rpr is not None else b""
        if segs and segs[-1].key == key:
            segs[-1].text += run.text
        else:
            segs.append(_Segment(key, run.text, run))
    return segs


def _replace_runs(p: Paragraph, pieces: list[tuple[Run, str]]) -> None:
    """Swap the paragraph's runs for copies of the given template runs holding new text."""
    new_elements = []
    for template, text in pieces:
        if not text:
            continue
        el = copy.deepcopy(template._r)
        for child in list(el):
            if child.tag != qn("w:rPr"):
                el.remove(child)
        Run(el, p).text = text
        new_elements.append(el)
    old = p._p.findall(qn("w:r"))
    anchor = old[0]
    for el in new_elements:
        anchor.addprevious(el)
    for r in old:
        p._p.remove(r)


def _rewrite(p: Paragraph, opts: HumanizeOptions, result: DocxResult) -> bool:
    segs = _segments(p)
    text = "".join(s.text for s in segs)
    weights: dict[bytes, int] = {}
    for s in segs:
        weights[s.key] = weights.get(s.key, 0) + len(s.text)
    base_key = max(weights, key=weights.get)
    base_run = next(s.run for s in segs if s.key == base_key)
    special = [s for s in segs if s.key != base_key and s.text.strip()]

    r = humanize(text, HumanizeOptions(
        intensity=opts.intensity, style=opts.style, seed=opts.seed, stages=opts.stages,
        protected_terms=opts.protected_terms + [s.text.strip() for s in special],
    ))
    out = r.text

    # Re-attach formatted runs at the positions where their text reappears.
    pieces: list[tuple[Run, str]] = []
    cursor = 0
    for s in special:
        needle = s.text.strip()
        idx = out.find(needle, cursor)
        if idx < 0:
            return False  # can't place it safely; leave the paragraph as it was
        pieces.append((base_run, out[cursor:idx]))
        pieces.append((s.run, needle))
        cursor = idx + len(needle)
    pieces.append((base_run, out[cursor:]))

    _replace_runs(p, pieces)
    result.words_in += r.words_in
    result.words_out += r.words_out
    result.changes.extend(r.changes)
    return True


def humanize_docx(data: bytes, options: HumanizeOptions, seed: int) -> DocxResult:
    doc = Document(io.BytesIO(data))
    result = DocxResult(data=b"", seed=seed)

    # Merged table cells yield the same paragraph more than once. Holding the lxml
    # elements keeps their proxies alive, so identity comparison is reliable.
    seen: set = set()
    for i, p in enumerate(_iter_paragraphs(doc)):
        if p._p in seen or not p.text.strip():
            continue
        seen.add(p._p)
        original = p.text
        if len(original.split()) < _MIN_WORDS:  # short headings and lines are kept as-is
            result.paragraphs.append(ParagraphRecord(original, original, "short"))
            continue
        result.paragraphs_total += 1
        # A distinct, reproducible seed per paragraph.
        opts = HumanizeOptions(intensity=options.intensity, style=options.style, seed=seed + i,
                               protected_terms=options.protected_terms, stages=options.stages)
        if _is_safe(p) and _rewrite(p, opts, result):
            result.paragraphs_rewritten += 1
            result.paragraphs.append(ParagraphRecord(original, p.text, "rewritten"))
        else:
            result.paragraphs_skipped += 1
            result.paragraphs.append(ParagraphRecord(original, original, "skipped"))

    buf = io.BytesIO()
    doc.save(buf)
    result.data = buf.getvalue()
    return result
