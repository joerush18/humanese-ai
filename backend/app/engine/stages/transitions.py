"""Rotate (or drop) the sentence-opening connectives AI text over-uses.

Connectives are grouped by discourse relation (roughly PDTB 2.0 senses), so a
replacement always keeps the original relation.
"""

import re

from ..context import Context

GROUPS: dict[str, dict[str, list[str]]] = {
    "addition": {
        "match": ["Furthermore", "Moreover", "Additionally", "In addition", "What is more", "Besides"],
        "academic": ["In addition", "Beyond this", "Also"],
        "casual": ["Also", "Plus", "On top of that"],
    },
    "contrast": {
        "match": ["However", "Nevertheless", "Nonetheless", "On the other hand", "Conversely"],
        "academic": ["Even so", "That said", "Still"],
        "casual": ["But", "Still", "That said"],
    },
    "result": {
        "match": ["Therefore", "Consequently", "As a result", "Thus", "Hence", "Accordingly"],
        "academic": ["As a result", "For this reason", "Because of this"],
        "casual": ["So", "Because of that", "That's why"],
    },
    "conclusion": {
        "match": ["In conclusion", "To conclude", "In summary", "To summarize", "Overall", "Ultimately", "All in all"],
        "academic": ["Taken together", "On balance", "In short"],
        "casual": ["All in all", "In the end", "When you add it all up"],
    },
    "example": {
        "match": ["For example", "For instance", "To illustrate"],
        "academic": ["For example", "As an illustration", "To take one case"],
        "casual": ["For example", "Say", "Take"],
    },
}

# Additive and summarising openers can often just be deleted.
DROPPABLE = {"addition", "conclusion"}

_LOOKUP = {m.lower(): name for name, g in GROUPS.items() for m in g["match"]}
_PATTERN = re.compile(
    r"(^|[.!?][\"')\]]?\s+)(" + "|".join(re.escape(m) for m in sorted(_LOOKUP, key=len, reverse=True)) + r"),\s+",
    re.IGNORECASE,
)


def run(text: str, ctx: Context) -> str:
    p = 0.5 + 0.5 * ctx.intensity
    register = "academic" if ctx.style in ("academic", "technical") else "casual"

    def repl(m: re.Match) -> str:
        lead, word = m.group(1), m.group(2)
        if not ctx.chance(p):
            return m.group(0)
        group = _LOOKUP[word.lower()]
        if group in DROPPABLE and ctx.chance(0.35):
            ctx.record("transitions", word + ",", "(removed)")
            return lead  # tidy pass re-capitalises the next word
        options = [o for o in GROUPS[group][register] if o.lower() != word.lower()]
        new = ctx.rng.choice(options)
        ctx.record("transitions", word + ",", new + ",")
        return f"{lead}{new}, "

    return _PATTERN.sub(repl, text)
