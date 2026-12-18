"""Vary sentence length ("burstiness"): split long sentences, fuse short ones.

Splits happen only at ", and" / ";" where the right side is a full clause with
its own subject, so both halves stay grammatical.
"""

from dataclasses import dataclass

from spacy.lang.en.stop_words import STOP_WORDS

from ..context import Context

LONG = 24    # words; candidates for splitting
SHORT = 14   # words; candidates for fusing

_LEAD_CONNECTIVES = {
    "also": "and", "plus": "and", "in addition": "and", "additionally": "and",
    "moreover": "and", "furthermore": "and",
    "however": "but", "still": "but", "even so": "but", "that said": "but", "yet": "but",
    "so": "so", "therefore": "so", "as a result": "so", "because of this": "so", "thus": "so",
}


@dataclass
class Piece:
    text: str
    lower_ok: bool      # first word may be lower-cased when this piece is fused onto another
    words: int
    fused: bool = False


def _lower_ok(token) -> bool:
    t = token.text
    return (
        token.pos_ != "PROPN"
        and t != "I"
        and not (len(t) > 1 and t[1].isupper())   # acronyms: AI, NASA
        and not t.startswith("§")                  # masked content
    )


def _word_count(span) -> int:
    return sum(1 for t in span if t.is_alpha)


def _capitalize(s: str) -> str:
    return s[:1].upper() + s[1:]


def _split(sent, ctx: Context) -> list[Piece]:
    whole = Piece(sent.text.strip(), _lower_ok(sent[0]), _word_count(sent))
    if whole.words < LONG or not ctx.chance(0.3 + 0.6 * ctx.intensity):
        return [whole]
    doc = sent.doc
    for t in sent:
        if t.i <= sent.start + 1 or t.i >= sent.end - 2:
            continue
        is_and = t.lower_ == "and" and t.dep_ == "cc" and doc[t.i - 1].text == ","
        is_semi = t.text == ";"
        if not (is_and or is_semi):
            continue
        right_head = next((c for c in t.head.children if c.dep_ == "conj" and c.i > t.i), None)
        if is_and and not (
            right_head is not None
            and right_head.pos_ in ("VERB", "AUX")
            and any(c.dep_ in ("nsubj", "nsubjpass", "expl") for c in right_head.children)
        ):
            continue
        cut = t.i - 1 if is_and else t.i           # drop the comma / semicolon
        left, right = doc[sent.start:cut], doc[t.i + 1:sent.end]
        if _word_count(left) < 6 or _word_count(right) < 6:
            continue
        left_text = left.text.rstrip() + "."
        right_text = _capitalize(right.text.strip())
        ctx.record("rhythm", sent.text, f"{left_text} {right_text}")
        return [
            Piece(left_text, _lower_ok(sent[0]), _word_count(left)),
            Piece(right_text, _lower_ok(doc[t.i + 1]), _word_count(right)),
        ]
    return [whole]


def _strip_connective(text: str) -> tuple[str, str] | None:
    """'However, the data ...' -> ('but', 'the data ...') when the next word is safe to lower-case."""
    head, sep, rest = text.partition(", ")
    if not sep or head.lower() not in _LEAD_CONNECTIVES:
        return None
    first = rest.split(" ", 1)[0]
    if first.lower() not in STOP_WORDS:   # might be a proper noun; don't lower-case it
        return None
    return _LEAD_CONNECTIVES[head.lower()], rest[:1].lower() + rest[1:]


def _fuse(pieces: list[Piece], ctx: Context) -> list[Piece]:
    out: list[Piece] = []
    for piece in pieces:
        prev = out[-1] if out else None
        if (
            prev is not None
            and not prev.fused
            and prev.text.endswith(".")
            and prev.words <= SHORT
            and piece.words <= SHORT
            and piece.text.endswith((".", "!"))
            and ctx.chance(0.2 + 0.5 * ctx.intensity)
        ):
            stripped = _strip_connective(piece.text)
            if stripped:
                conj, rest = stripped
            elif piece.lower_ok:
                conj, rest = "and", piece.text[:1].lower() + piece.text[1:]
            else:
                conj = None
            if conj:
                fused = f"{prev.text[:-1]}, {conj} {rest}"
                ctx.record("rhythm", f"{prev.text} {piece.text}", fused)
                out[-1] = Piece(fused, prev.lower_ok, prev.words + piece.words, fused=True)
                continue
        out.append(piece)
    return out


def run(line: str, ctx: Context, nlp) -> str:
    doc = nlp(line)
    pieces: list[Piece] = []
    for sent in doc.sents:
        pieces.extend(_split(sent, ctx))
    pieces = _fuse(pieces, ctx)
    new = " ".join(p.text for p in pieces)
    if new == " ".join(s.text.strip() for s in doc.sents):
        return line  # nothing changed: keep the original spacing
    indent = line[: len(line) - len(line.lstrip())]
    return indent + new
