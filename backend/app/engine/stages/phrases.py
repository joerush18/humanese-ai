"""Replace cliché multi-word phrases and AI-favourite words from rules/phrases.json."""

import json
import re
from functools import lru_cache
from pathlib import Path

from ..context import Context, match_case

RULES_FILE = Path(__file__).resolve().parent.parent / "rules" / "phrases.json"


def _compile(phrase: str) -> re.Pattern:
    body = r"\s+".join(re.escape(w) for w in phrase.split())
    if phrase[0].isalnum():
        body = r"\b" + body
    if phrase[-1].isalnum():
        body += r"\b"
    # Capture a preceding article so "a crucial" -> "an important" stays grammatical.
    return re.compile(r"(?:\b(?P<art>an?)\s+)?(?P<body>" + body + ")", re.IGNORECASE)


# Spelling vs sound: "a used", "a one-off", "an hour".
_CONSONANT_SOUND = ("use", "usu", "uni", "uti", "eu", "one", "once", "ur")
_VOWEL_SOUND = ("hour", "honest", "honor", "honour", "heir")


def _article_for(word: str, original: str) -> str:
    w = word.lower()
    vowel = (w[:1] in "aeiou" and not w.startswith(_CONSONANT_SOUND)) or w.startswith(_VOWEL_SOUND)
    return match_case(original, "an" if vowel else "a")


@lru_cache(maxsize=1)
def _rules() -> list[tuple[re.Pattern, list[str]]]:
    data = json.loads(RULES_FILE.read_text())
    # Longest phrases first so "plays a crucial role in" wins over "crucial".
    rules = sorted(data["rules"], key=lambda r: len(r["match"]), reverse=True)
    return [(_compile(r["match"]), r["replace"]) for r in rules]


def run(text: str, ctx: Context) -> str:
    p = 0.4 + 0.6 * ctx.intensity

    for pattern, options in _rules():
        def repl(m: re.Match) -> str:
            body = m.group("body")
            art = m.group("art")
            if not ctx.chance(p):
                return m.group(0)
            new = match_case(body, ctx.rng.choice(options))
            ctx.record("phrases", body, new or "(removed)")
            if art is None:
                return new
            if not new:
                return art
            return f"{_article_for(new, art)} {new}"

        text = pattern.sub(repl, text)
    return text
