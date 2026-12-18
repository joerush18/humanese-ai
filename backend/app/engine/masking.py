"""Hide text that must never be rewritten behind placeholders, then restore it.

Placeholders look like ``§0§``: they have no letter case (so capitalisation
fixes can't corrupt them) and no stage treats them as words.
"""

import re

# Things that should survive byte-for-byte.
_BUILTIN_PATTERNS = [
    r"https?://\S+",                                   # URLs
    r"[\w.+-]+@[\w-]+\.[\w.]+",                        # emails
    r"`[^`\n]+`",                                      # inline code
    r"\$[^$\n]+\$",                                    # inline LaTeX math
    r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})*",    # LaTeX commands
    r"\[\d+(?:\s*[,–-]\s*\d+)*\]",                     # IEEE citations [1], [2-4]
    r"\([A-Z][A-Za-z'-]+(?: et al\.)?,? \d{4}[a-z]?\)",  # APA (Smith, 2020)
    r"\"[^\"\n]{1,300}\"",                             # direct quotes
]

_PLACEHOLDER = re.compile(r"§(\d+)§")


class Masker:
    def __init__(self, protected_terms: list[str] | None = None):
        terms = sorted({t.strip() for t in (protected_terms or []) if t.strip()}, key=len, reverse=True)
        # Protected terms match case-insensitively; the built-in patterns don't.
        patterns = [r"(?i:(?<!\w)" + re.escape(t) + r"(?!\w))" for t in terms] + _BUILTIN_PATTERNS
        self._regex = re.compile("|".join(f"(?:{p})" for p in patterns))
        self._saved: list[str] = []

    def mask(self, text: str) -> str:
        def repl(m: re.Match) -> str:
            self._saved.append(m.group(0))
            return f"§{len(self._saved) - 1}§"

        return self._regex.sub(repl, text)

    def unmask(self, text: str) -> str:
        return _PLACEHOLDER.sub(lambda m: self._saved[int(m.group(1))], text)
