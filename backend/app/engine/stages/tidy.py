"""Clean up after the other stages: spacing, punctuation, sentence capitals."""

import re

_SENTENCE_START = re.compile(r"(^\s*|(?<!\be\.g)(?<!\bi\.e)[.!?][\"')\]]?\s+)([a-z])")


def run(text: str) -> str:
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*,", ",", text)
    text = re.sub(r"^\s*,\s*", "", text)
    return _SENTENCE_START.sub(lambda m: m.group(1) + m.group(2).upper(), text)
