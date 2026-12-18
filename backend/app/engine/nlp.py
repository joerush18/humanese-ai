"""Lazy loaders for the NLP resources (loaded once per process)."""

from functools import lru_cache

import nltk
import spacy


@lru_cache(maxsize=1)
def get_nlp():
    # NER is used to skip named entities; nothing else is disabled because the
    # rhythm stage needs the dependency parse.
    return spacy.load("en_core_web_sm")


@lru_cache(maxsize=1)
def get_wordnet():
    from nltk.corpus import wordnet as wn

    try:
        wn.synsets("test")
    except LookupError:
        nltk.download("wordnet", quiet=True)
        nltk.download("omw-1.4", quiet=True)
        wn.ensure_loaded()
    return wn


def warm_up() -> None:
    get_nlp()
    get_wordnet()
