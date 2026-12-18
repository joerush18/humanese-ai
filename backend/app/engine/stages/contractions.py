"""Contract for casual registers, expand for academic/technical ones."""

import re

from ..context import Context, match_case

PAIRS = [
    ("do not", "don't"), ("does not", "doesn't"), ("did not", "didn't"),
    ("is not", "isn't"), ("are not", "aren't"), ("was not", "wasn't"), ("were not", "weren't"),
    ("has not", "hasn't"), ("have not", "haven't"), ("had not", "hadn't"),
    ("will not", "won't"), ("would not", "wouldn't"), ("should not", "shouldn't"),
    ("could not", "couldn't"), ("cannot", "can't"),
    ("they are", "they're"), ("we are", "we're"), ("you are", "you're"), ("I am", "I'm"),
    ("it is", "it's"), ("that is", "that's"), ("there is", "there's"),
]

# "it is" etc. can't be contracted at the end of a clause ("I know what it is.").
_NEEDS_FOLLOWER = {"it is", "that is", "there is", "they are", "we are", "you are", "I am"}


def _pattern(phrase: str) -> re.Pattern:
    body = r"\b" + re.escape(phrase).replace(r"\ ", r"\s+") + r"\b"
    if phrase in _NEEDS_FOLLOWER:
        body += r"(?=\s+[A-Za-z])"
    return re.compile(body, re.IGNORECASE)


_CONTRACT = [(_pattern(full), short) for full, short in PAIRS]
_EXPAND = [(re.compile(r"\b" + re.escape(short) + r"\b", re.IGNORECASE), full) for full, short in PAIRS]


def run(text: str, ctx: Context) -> str:
    table = _EXPAND if ctx.style in ("academic", "technical") else _CONTRACT
    p = 0.5 + 0.5 * ctx.intensity
    for pattern, target in table:
        def repl(m: re.Match) -> str:
            if not ctx.chance(p):
                return m.group(0)
            new = match_case(m.group(0), target)
            ctx.record("contractions", m.group(0), new)
            return new

        text = pattern.sub(repl, text)
    return text
