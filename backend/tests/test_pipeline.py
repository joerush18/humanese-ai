from fastapi.testclient import TestClient

from app.engine import HumanizeOptions, StageFlags, humanize
from app.main import app

AI_TEXT = (
    "Furthermore, it is important to note that artificial intelligence plays a crucial role in modern "
    "healthcare. Moreover, machine learning models can analyze large datasets to identify patterns that "
    "humans might miss. In conclusion, the integration of AI into clinical workflows has the potential "
    "to significantly improve patient outcomes and reduce costs."
)


def test_same_seed_same_output():
    a = humanize(AI_TEXT, HumanizeOptions(seed=7))
    b = humanize(AI_TEXT, HumanizeOptions(seed=7))
    assert a.text == b.text and a.seed == 7


def test_rewrites_and_reports_changes():
    r = humanize(AI_TEXT, HumanizeOptions(seed=1, intensity=100))
    assert r.text != AI_TEXT
    assert r.changes
    assert "it is important to note" not in r.text.lower()
    assert not r.text.startswith("Furthermore")


def test_zero_intensity_still_valid_text():
    r = humanize(AI_TEXT, HumanizeOptions(seed=1, intensity=0))
    assert r.text[0].isupper() and r.text.endswith(".")


def test_protected_terms_urls_and_citations_survive():
    text = "Furthermore, Acme Robust Engine utilizes data from https://example.com/a?b=1 [3]."
    r = humanize(text, HumanizeOptions(seed=3, intensity=100, protected_terms=["Acme Robust Engine"]))
    assert "Acme Robust Engine" in r.text
    assert "https://example.com/a?b=1" in r.text
    assert "[3]" in r.text
    assert "§" not in r.text


def test_newlines_and_paragraphs_preserved():
    text = "First paragraph is here.\n\nSecond one follows.\n- a list item"
    r = humanize(text, HumanizeOptions(seed=2))
    assert r.text.count("\n") == text.count("\n")


def test_casual_style_contracts():
    r = humanize("We do not think it is ready.", HumanizeOptions(seed=1, intensity=100, style="casual",
                                                                  stages=StageFlags(synonyms=False)))
    assert "don't" in r.text and "it's" in r.text


def test_academic_style_expands():
    r = humanize("We don't think it's ready.", HumanizeOptions(seed=1, intensity=100,
                                                               stages=StageFlags(synonyms=False)))
    assert "do not" in r.text and "it is" in r.text


def test_long_sentence_gets_split():
    text = ("The research team collected samples from twelve sites across the northern region, and "
            "the laboratory staff analysed every sample within two weeks of collection.")
    r = humanize(text, HumanizeOptions(seed=1, intensity=100, stages=StageFlags(
        phrases=False, transitions=False, contractions=False, synonyms=False)))
    assert r.text.count(".") == 2


def test_api_roundtrip_and_validation():
    with TestClient(app) as client:
        ok = client.post("/v1/humanize", json={"text": AI_TEXT, "seed": 5})
        assert ok.status_code == 200
        body = ok.json()
        assert body["seed"] == 5 and body["text"] and isinstance(body["changes"], list)
        assert client.post("/v1/humanize", json={"text": ""}).status_code == 422
        assert client.get("/v1/health").json() == {"status": "ok"}


def test_phrase_swap_fixes_article():
    for seed in range(20):
        r = humanize("This is a crucial step and an utilized method.", HumanizeOptions(
            seed=seed, intensity=100, stages=StageFlags(synonyms=False, rhythm=False, transitions=False)))
        assert "a important" not in r.text and "an used" not in r.text and "an key" not in r.text
        assert "a used method" in r.text
