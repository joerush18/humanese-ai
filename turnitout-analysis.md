# How Turnitout's "Plagiarism & AI Remover" works

Analyzed 2026-12-18 against https://turnitout.streamlit.app/?page=remover (Turnitout v2.8).
Sources: REA browser captures (evidence ev_e418b532…, ev_06fc7314…), the backend's public
OpenAPI spec, the developer's public docs repo, and one live run of the tool.

## Architecture (observed)

- **Frontend:** a Streamlit app on Streamlit Community Cloud. The page at `?page=remover`
  is Streamlit's shell, and the real UI loads in an iframe at `/~/+/`. The app has 4 pages:
  Plagiarism & AI Remover, Code Comment Humanizer, Citation Inserter, Pairwise Similarity.
- **Backend:** a FastAPI service on Google Cloud Run (us-central1):
  `https://turnitout-api-h3323pzx2q-uc.a.run.app` ("Turnitout Enterprise AI Humanization API" v3.0.0).
  Public endpoints include `POST /v1/humanize`, `/v1/humanize/file`, `/v1/humanize/file/quote`,
  `/v1/detect`, `/v1/citations`, `GET /v1/quota` and `/v1/health`. They need the `X-API-Key` header,
  and use is billed per word, with a separate USD balance for files.
  The browser also POSTs to an undocumented `/v1/state` endpoint, and the backend serves
  `/go/...` redirect links (WhatsApp, scholarship ads).
- **Scaling:** the UI links to "Server 5/6/7" worker nodes and claims a "distributed 8-node cluster".
  These are probably mirror Streamlit deployments (an inference).
- **Engine stack** (as listed in the sidebar's "Linguistic Engine Health"): spaCy, wordfreq (Zipf
  frequencies), lemminflect, WordNet. **No LLM is involved.** The developer states plainly that it
  "does not use AI to fix AI".
- The engine source is **closed**. The GitHub repo `AhmadHassan-BTed/Turnitout-Humanizer` holds only
  docs and a site. Its `docs/architecture.md` names the modules `turnitout.core.modifier`,
  `doc_processor`, `citation_engine` and `rules`.

## The pipeline

The engine is deterministic and rule-based, and the seed can be fixed. Each step below maps to an
API flag, and the flags marked ✓ are on by default:

1. Placeholder masking: LaTeX commands, formatting and `protected_terms` are masked before any rewrite.
2. ✓ `phrase_rewrite`: a catalog of over 4,068 rules that replace AI clichés ("it is important to note", "plays a crucial role").
3. ✓ `synonyms`: WordNet synonyms, filtered by wordfreq and inflected with lemminflect. `synonym_alignment` defaults to 0.85.
4. ✓ `determiner_swap`: varies articles and demonstratives.
5. ✓ `voice_transform`: converts active voice to passive and passive to active.
6. ✓ `sentence_fusion`: joins short adjacent sentences with conjunctions.
7. ✓ `transition_inject` and `discourse_rotate`: rotate connectives using the PDTB 2.0 taxonomy ("Furthermore" becomes "Keep in mind").
8. ✓ `clause_reorder` and `info_reorder`: move clauses and adverbials.
9. ✓ `nominalization`: converts between verbs and abstract nouns.
10. ✓ `appositive`: inserts parentheticals and acronym expansions.
11. ✓ `contraction`: expands or contracts words to fit the tone.
12. ✓ `split_compound`.
13. ✓ `ngram_audit`: breaks up any 5-gram that survives the earlier steps.
14. ✓ `ai_tell_scrubber`.
15. `conceptual_bridge`: off by default.
16. Optional extras: citation insertion and "voice match" against a writing sample.

The knobs are `intensity` (10–100, default 70) and `style` (academic, conversational, casual or
technical). The stated goal is to raise **perplexity and burstiness**, the two statistics
detectors measure.

Document handling: `.docx` is edited in place at the XML-run (`w:r`) level, which keeps
formatting. `.tex`, `.xlsx`, `.csv`, `.md` and `.zip` are also accepted. For code, a
string-aware comment scanner rewrites only comments and docstrings.

## Live test (intensity 75, defaults)

Input (51 words):
> Furthermore, it is important to note that artificial intelligence plays a crucial role in modern healthcare. Moreover, machine learning models can analyze large datasets to identify patterns that humans might miss. In conclusion, the integration of AI into clinical workflows has the potential to significantly improve patient outcomes and reduce costs.

Output (63 words, 17 transformations, 17.8 s):
> Keep in mind that artificial intelligence is big for modern healthcare, and machine learning models can, more accurately, evaluate large datasets to spot patterns that humans might (in practice) miss, in many respects. When you add it all up, the potential is had by the integration of AI into the clinical workflows to significantly boost patient outcomes and reduce costs, in real-world scenarios.

What each change was:
- Phrase rewrites: "Furthermore, it is important to note" became "Keep in mind", "plays a crucial role in" became "is big for", and "In conclusion" became "When you add it all up".
- Sentence fusion: "Moreover, …" was joined into the first sentence with ", and".
- Synonyms: analyze became evaluate, identify became spot, and improve became boost.
- Hedge and parenthetical injection: "more accurately", "(in practice)", "in many respects" and "in real-world scenarios" were added.
- Determiner swap: "clinical workflows" became "the clinical workflows".
- Voice transform: "the integration … has the potential" became "the potential is had by the integration", which is ungrammatical.

## Takeaways

- It is a classic rule-based paraphraser tuned against detector statistics, not a model-based rewriter.
- Strengths: free, deterministic, safe with formatting (DOCX, LaTeX and code), and it never changes `protected_terms`.
- Weaknesses: word count grows by about 20%, the text gets padded with filler hedges, and the voice
  transform can break grammar. Meaning drifts too ("more accurately" adds a claim the original never made).
- The "Telemetry & Transformation Breakdown" panel was empty in our run.

## Unknowns

- Whether the Streamlit server runs the engine itself or calls the Cloud Run API. Only `/v1/state`
  was seen being called from the browser.
- The exact rule catalog and the per-stage logic, because the engine source isn't public.

---

# Turnitout Enterprise API (researched 2026-12-18)

Sources: `ENTERPRISE_API.md` and `docs/api.html` in the public Turnitout-Humanizer repo, plus the live
API's `/openapi.json`. There is no feature called "Enterprise Mode". The enterprise offering is a paid REST API.

## What it is
- The same rule engine as the free Streamlit app, sold as an API on Google Cloud Run.
- **Sales-led only.** There is no sign-up, pricing page or dashboard. Keys (`tot_live_…`) are issued by hand
  by the solo developer, who is reached over WhatsApp or email. Unauthenticated calls return 401.
- Endpoints:
  - `POST /v1/humanize`: text, up to 50k characters.
  - `POST /v1/humanize/file`: files up to 30 MB, in docx, xlsx, csv, py, tex, md, txt or zip.
  - `POST /v1/humanize/file/quote`: a free dry run that returns the price and whether you can afford it.
  - `POST /v1/citations` and `POST /v1/detect`.
  - `GET /v1/quota` and `GET /v1/health`.
- Every rewrite step can be switched on or off, and so can every flag in the "checklist". A `seed` makes output reproducible.

## Billing model (from example responses; no public price list)
- **Two balances.** Words are drawn from a quota (the example shows $0.10 per 1k words and a 500k quota), and files
  also pay a container fee from a separate USD balance (the example shows 3¢/MB).
- Text in an unsupported language comes back unchanged and isn't charged. Archives that are only partly
  rewritten get a partial refund, reported in `X-Turnitout-Words-Refunded`.
- Charges are reported in response headers: `X-Turnitout-Words-Charged`, `-Remaining`, `-File-Fee-*`.

## Claims vs evidence
| Claim | Assessment |
|---|---|
| "Zero AI signatures on Turnitin, GPTZero, CopyLeaks, ZeroGPT ✅ Verified" | No test data is published. Our own rule engine, which works the same way, is still flagged by ZeroGPT. Treat it as marketing. |
| "Wipes Claude/SynthID tracking tokens, zero-width chars, C2PA" | Removing zero-width characters and metadata is trivial. SynthID-Text is a statistical watermark in which words are chosen, not hidden characters. Only rewording weakens it, and there is no evidence the engine does that reliably. |
| "Sub-150 ms latency" | Our live run on the free tier took 17.8 s for 51 words. The enterprise tier may be faster; unverified. |
| "Python 3.14, 8-node cluster, 99.9% SLA" | Unverified. No status page or SLA terms are published. |
| "Zero phantom citations" | Contradicted by its own `/v1/citations`, which returns made-up BibTeX entries (`Smith2024…`, invented DOIs) with a header telling the user to paste them into ChatGPT or Claude to "auto-fill" real ones. |

## Takeaways for Humanize
- **Opening:** self-serve. Offer sign-up, Stripe billing, an API key dashboard and a public price list. Turnitout's sales-by-WhatsApp model doesn't scale and limits trust.
- **Worth borrowing:**
  - the free `quote` dry-run endpoint
  - the `quota` endpoint
  - charges reported in response headers
  - no charge when nothing was changed
  - seeds for reproducible output
- **Don't copy:**
  - fabricated citations, which carry academic-misconduct and liability risk
  - unverifiable "verified evasion" claims, which are consumer-protection and payment-processor risk
