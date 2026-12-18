"""Swap content words for common synonyms from the word's most frequent WordNet sense.

Only the first synset is used, which keeps meaning drift low. Candidates must be
single, common words (wordfreq Zipf score), and are re-inflected with
lemminflect to the original token's tag (e.g. VBD -> past tense).
"""

from lemminflect import getInflection
from wordfreq import zipf_frequency

from ..context import Context, match_case
from ..nlp import get_wordnet

_WN_POS = {"ADJ": "a", "ADV": "r", "VERB": "v", "NOUN": "n"}

# Verbs whose synonyms are almost always wrong in context.
_SKIP_LEMMAS = {
    "be", "have", "do", "make", "get", "go", "take", "give", "come", "say", "see",
    "know", "let", "put", "seem", "become", "use", "need", "want", "like", "mean",
}

_MIN_ZIPF = 3.2  # roughly: appears at least a few times per million words


def _candidates(lemma: str, pos: str) -> list[str]:
    wn = get_wordnet()
    synsets = wn.synsets(lemma, pos=_WN_POS[pos])
    if not synsets:
        return []
    sense = synsets[0]
    floor = max(_MIN_ZIPF, zipf_frequency(lemma, "en") - 1.5)
    seen: list[str] = []
    for name in sense.lemma_names():
        word = name.lower()
        if (
            word not in seen
            and word.isalpha()
            and word != lemma
            and word[:4] != lemma[:4]          # skips spelling variants: analyze/analyse
            and zipf_frequency(word, "en") >= floor
            # Drift guard: the candidate's own most common sense must be this sense.
            # Rejects identify->place, miss->lose, humans->men.
            and wn.synsets(word, pos=_WN_POS[pos])[:1] == [sense]
        ):
            seen.append(word)
    return seen


def _inflect(lemma: str, tag: str) -> str | None:
    forms = getInflection(lemma, tag=tag)
    return forms[0] if forms else None


def run(text: str, ctx: Context, nlp) -> str:
    allowed = {"ADJ", "ADV", "VERB"}
    if ctx.intensity >= 0.85:
        allowed.add("NOUN")  # nouns drift the most, so only at high intensity
    p = 0.45 * ctx.intensity

    doc = nlp(text)
    out = [t.text_with_ws for t in doc]
    for t in doc:
        if (
            t.pos_ not in allowed
            or t.is_stop
            or not t.is_alpha
            or len(t.text) < 4
            or t.ent_type_
            or t.lemma_.lower() in _SKIP_LEMMAS
            or t.dep_ in ("aux", "auxpass", "neg", "compound")
            or any(c.dep_ == "compound" for c in t.children)   # part of a term: "machine learning"
            or not ctx.chance(p)
        ):
            continue
        options = _candidates(t.lemma_.lower(), t.pos_)
        if not options:
            continue
        new = _inflect(ctx.rng.choice(options), t.tag_)
        if not new or not new.isalpha() or new.lower() == t.lower_:
            continue
        new = match_case(t.text, new)
        out[t.i] = new + t.whitespace_
        prev = t.i - 1
        if prev >= 0 and doc[prev].lower_ in ("a", "an"):
            article = "an" if new[0].lower() in "aeiou" else "a"
            out[prev] = match_case(doc[prev].text, article) + doc[prev].whitespace_
        ctx.record("synonyms", t.text, new)
    return "".join(out)
