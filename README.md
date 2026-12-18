# Humanize

Rewrite drafts so they read naturally, and review every change. Rule-based (spaCy + WordNet), with no AI model.

- `backend/`: FastAPI engine. Deterministic when you pass a seed.
- `frontend/`: Next.js 16 app.
  - **Humanizer** (`/`): paste text, pick a strength, and get a card per paragraph. Each card has re-run, copy and word-level changes.
  - **Documents** (`/documents`): upload a `.docx`, review it side by side, and download it with the formatting kept.

## Screenshots

![Humanizer: draft on the left, one rewritten card per paragraph on the right](docs/screenshots/humanizer.png)

**Show changes** marks each word-level edit inline:

![Humanizer with word changes shown](docs/screenshots/humanizer-changes.png)

| Upload a `.docx` | Review side by side, then download |
|---|---|
| ![Upload dialog with strength slider](docs/screenshots/upload.png) | ![Document review with original and humanized paragraphs](docs/screenshots/document-review.png) |

| Dark theme | Phone |
|---|---|
| ![Humanizer in dark theme](docs/screenshots/humanizer-dark.png) | <img src="docs/screenshots/mobile.png" alt="Humanizer on a phone" width="260"> |

The screenshots were taken from the running app with a fixed seed. The sample document is [`samples/essay.docx`](samples/essay.docx).

## Run

```bash
# backend (Python 3.12 via uv)
cd backend
uv sync
uv run python -c "import nltk; nltk.download('wordnet'); nltk.download('omw-1.4')"
uv run uvicorn app.main:app --reload --port 8000     # API docs at http://localhost:8000/docs
uv run pytest

# frontend
cd frontend
cp .env.example .env.local
npm run dev                                          # http://localhost:3000
```

Set `ALLOWED_ORIGINS` on the backend (comma-separated) when the frontend isn't on `localhost:3000`.

## API

`POST /v1/humanize` takes JSON and returns JSON:

```json
{ "text": "...", "intensity": 60, "style": "academic", "seed": null,
  "protected_terms": ["Acme"], "stages": { "synonyms": true, "rhythm": true } }
```

The response holds `text`, `seed` (reuse it to reproduce the output), `changes[]` (`stage`, `before`, `after`), the word counts and `elapsed_ms`.

`POST /v1/humanize/file` takes a multipart form:
- `file` is a `.docx` of up to 15 MB.
- The other fields are the same as above. `protected_terms` and `stages` are sent as JSON strings.
- `response=file` (the default) returns the `.docx`, with stats in the `X-Humanize-Stats` header.
- `response=json` returns `{filename, stats, paragraphs: [{original, humanized, status}], file_base64}`, which is what the review screen uses.

### How `.docx` is handled

- Each paragraph is rewritten as a whole.
- Runs whose formatting differs from the rest of the paragraph (bold or italic terms, coloured words) are protected, then re-attached to a copy of their original run. Formatting stays on the same words.
- Tables, headers and footers are included.
- Paragraphs with hyperlinks, fields, images or tracked changes are left untouched (`status: "skipped"`).
- Lines under 3 words are kept as-is (`status: "short"`).

## Pipeline (`backend/app/engine/`)

| Step | File | What it does |
|---|---|---|
| mask | `masking.py` | Hides protected terms, URLs, emails, code, LaTeX, citations and quotes |
| phrases | `stages/phrases.py` + `rules/phrases.json` | Replaces cliché phrases. Add rules to the JSON |
| transitions | `stages/transitions.py` | Rotates or drops sentence-opening connectives, keeping the same discourse relation |
| contractions | `stages/contractions.py` | Expands for academic/technical, contracts for casual |
| synonyms | `stages/synonyms.py` | WordNet's top sense only, with a drift guard. Skips compounds and named entities |
| rhythm | `stages/rhythm.py` | Splits long sentences at full clauses and fuses short neighbours |
| tidy | `stages/tidy.py` | Fixes spacing, punctuation and sentence capitals |

## Next steps

- Meaning guard: roll back rewrites whose sentence embedding drifts too far.
- `.tex` and `.md` files.
- More phrase rules.
- Accounts, quotas and billing.
