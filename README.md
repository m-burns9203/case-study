# PartSelect Agentic Chat Assistant

Case-study submission for Instalily — June 2026. A scoped chat agent for refrigerator and dishwasher parts on PartSelect.com.

> **TL;DR** — Anthropic Sonnet 4.6 tool-calling loop, deterministic compatibility lookups, two-layer scope filter (Haiku pre-classifier + system-prompt fallback), FastAPI/SSE streaming backend, restyled React frontend with rich product cards and a working cart. Handles the three canonical case-study queries plus 9 edge cases including a two-turn pronoun-resolution compatibility check.

---

## Quick start

```bash
# 1. Backend
cd backend
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add ANTHROPIC_API_KEY for live mode, or
                              # leave PS_MOCK_LLM=1 for canned-reply mode
uvicorn app:app --reload --port 8000

# 2. Frontend (in another terminal)
cd frontend
npm install
npm start                     # opens http://localhost:3000
```

Then click one of the suggested prompts, or try the marquee scenario:

1. `Tell me about PS11752778.`
2. *(in the same conversation)* `Is this part compatible with my WDT780SAEM1 model?`

The agent calls `check_compatibility`, returns the deterministic `not_compatible` verdict (PS11752778 is a *refrigerator* part; WDT780SAEM1 is a *dishwasher*), and the card renders a red ✗ badge. This is the hallucination-resistance demo.

### Mock mode

`PS_MOCK_LLM=1` (the default in `.env.example`) runs canned responses for the three canonical queries and the deflection path — no Anthropic API key needed. Use it to iterate on the frontend without burning tokens, or to record the Loom demo when offline.

### Run the test suite

```bash
cd backend && source .venv/bin/activate
python -m pytest tests/ -v     # 21 tests: tool unit tests + scenario tests
python scripts/demo_repl.py    # CLI exercise of all canonical queries
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│ Frontend — React (CRA template, restyled)              │
│  • Streaming chat UI, suggested-prompt chips            │
│  • Product cards with compatibility badges              │
│  • Status chips ("Checking compatibility…")             │
│  • Slide-out cart drawer                                │
└──────────────────────────┬──────────────────────────────┘
                           │ POST /api/chat (SSE)
                           │   • session / guardrail events
                           │   • status (tool now running)
                           │   • card (one per unique part)
                           │   • text_delta (assistant text)
                           │   • done (stop_reason)
┌──────────────────────────┴──────────────────────────────┐
│ Backend — FastAPI + Anthropic SDK                       │
│  ┌─ Guardrail (Haiku 4.5, scope pre-classifier) ──┐    │
│  │  in_scope | out_of_scope | ambiguous            │    │
│  └────────────────────────────────────────────────┘    │
│  ┌─ Agent loop (Sonnet 4.6, Messages API + tools)┐    │
│  │  max 8 iterations, graceful stop              │    │
│  └────────────────────────────────────────────────┘    │
│  ┌─ Tools layer (7 deterministic tools) ─────────┐    │
│  │  search_parts, get_part_details,              │    │
│  │  check_compatibility, diagnose_issue,         │    │
│  │  get_installation_info, get_order_status,     │    │
│  │  manage_cart                                  │    │
│  └────────────────────────────────────────────────┘    │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────┐
│ Data layer                                              │
│  • parts.json (25 curated parts, real PartSelect data)  │
│  • symptom_guides.json (15 troubleshooting guides)      │
│  • orders.json (7 mock orders)                          │
│  • SearchIndex (TF-IDF over parts + symptoms;           │
│    swappable for Pinecone/pgvector in production)       │
└─────────────────────────────────────────────────────────┘
```

---

## Why this design

### Compatibility is deterministic, not LLM-judged

`check_compatibility(part_number, model_number)` is a pure lookup against the curated dataset (`backend/tools/compatibility.py`). It returns one of four **explicit** verdicts:

- `compatible` — pair is in the dataset
- `not_compatible` — both part and model are known; pair is not in the dataset
- `unknown_model` — model not in our data
- `unknown_part` — part not in our catalog

The system prompt forbids asserting compatibility from memory. This is the single most important hallucination guard. Demo it on PS11752778 (refrigerator door bin) × WDT780SAEM1 (a dishwasher) — the honest answer is `not_compatible`, and the agent says so up front.

### The cards protocol keeps the LLM out of UI rendering

Tool results carry the full card payload (`name`, `part_number`, `price_usd`, `image_url`, `product_url`, `in_stock`, `compatibility`). The backend extracts cards from each tool result, dedupes by `part_number`, and emits them as separate SSE `card` events. The frontend renders cards from those events, never from text.

The agent **never generates URLs or image links in prose**, so it's structurally impossible for it to hallucinate a broken or wrong link during the demo. See `extract_cards()` in `backend/tools/registry.py`.

### Two-layer scope filter

A cheap Haiku call classifies every user message as `in_scope | out_of_scope | ambiguous` before the main agent runs. Out-of-scope returns a canned one-line deflection — saving Sonnet tokens and guaranteeing scope compliance. The main agent's system prompt has the same scope rule as a fallback, so a permissive `ambiguous` verdict still gets handled correctly downstream. See `backend/agent/guardrail.py`.

### Conversation context via standard message history

"This part" resolves from message history through the standard Anthropic Messages API — no retrieval hack required. The two-turn pronoun test in `tests/test_scenarios.py::test_compatibility_negative_marquee` proves this works, and the SSE handler appends every user/assistant turn to the session's history list before the next call.

### TF-IDF for the search index

The corpus is small (~40 documents = 25 parts + 15 symptom guides), so TF-IDF over a unified document corpus gives a clean baseline at zero external-dependency cost. The `SearchIndex` class in `backend/data/db.py` is the swap point for a production embeddings store — replace `_build_tfidf` with an embedding client and `query` with a vector search; the agent loop and tool layer don't change.

---

## Tools (Anthropic tool-use schemas)

| Tool | Purpose |
|---|---|
| `search_parts(query, appliance_type, brand?, max_results?)` | Hybrid search: exact PS/MPN → TF-IDF over names, descriptions, symptoms |
| `get_part_details(part_number)` | Full record by PartSelect or manufacturer part number |
| `check_compatibility(part_number, model_number)` | **Deterministic** lookup; returns one of four verdicts |
| `diagnose_issue(appliance_type, symptom, brand?)` | Symptom → ranked causes → candidate parts |
| `get_installation_info(part_number)` | Difficulty, time estimate, summarized steps, video link |
| `get_order_status(order_id)` | Order lookup (mock dataset) |
| `manage_cart(action, part_number?, quantity?)` | Session-scoped cart: add / remove / view |

Every tool is a pure function over the data layer — no LLM calls inside tools, no network I/O at request time. All covered by unit tests in `backend/tests/test_tools.py`.

---

## Project structure

```
partselect-agent/
├── CLAUDE.md                    # the contract that drove the build
├── README.md                    # this file
├── instalily-prep/              # pre-flight artifacts (test scenarios, Loom script, slides)
├── backend/
│   ├── app.py                   # FastAPI + SSE
│   ├── agent/
│   │   ├── loop.py              # tool-calling loop (mock + live)
│   │   ├── prompts.py           # SYSTEM_PROMPT + GUARDRAIL_PROMPT
│   │   └── guardrail.py         # Haiku scope pre-classifier
│   ├── tools/
│   │   ├── registry.py          # tool schemas + dispatch + extract_cards
│   │   ├── parts.py             # search_parts, get_part_details, get_installation_info
│   │   ├── compatibility.py     # check_compatibility (the deterministic guard)
│   │   ├── diagnosis.py         # diagnose_issue
│   │   ├── orders.py            # get_order_status
│   │   └── cart.py              # manage_cart
│   ├── data/
│   │   ├── parts.json
│   │   ├── symptom_guides.json
│   │   ├── orders.json
│   │   └── db.py                # Store + SearchIndex
│   ├── tests/
│   │   ├── test_tools.py        # 17 unit tests
│   │   └── test_scenarios.py    # 4 end-to-end scenario tests via mock loop
│   └── scripts/
│       └── demo_repl.py         # CLI exercise of all canonical queries
└── frontend/
    └── src/
        ├── App.js               # branded shell + cart drawer
        ├── api/api.js           # SSE consumer
        └── components/
            ├── ChatWindow.js
            ├── ProductCard.js   # cards with compatibility badge
            ├── StatusChip.js    # streaming tool-status pills
            ├── SuggestedPrompts.js
            └── CartDrawer.js
```

---

## Extensibility

Three axes the architecture is designed for:

1. **More appliance categories** → add an enum value to the `appliance_type` field, load more curated data into `parts.json`/`symptom_guides.json`. Tool schemas don't change.
2. **More tools** → add a schema entry to `TOOL_SCHEMAS`, a function in `tools/`, a dispatch case in `registry.dispatch`. ~20 lines per tool. Examples: `find_local_repair_tech`, `schedule_install_call`, `check_warranty`.
3. **Production data ingestion** → swap the static `parts.json` for an event-driven crawler against PartSelect's catalog (Bright Data, ScrapingBee, or an internal feed). `SearchIndex` swaps from TF-IDF to Pinecone/pgvector behind the same `query` interface.

Scaling notes:

- Backend is stateless. Session state (`history`, `cart`) moves from the in-memory dict to Redis.
- Tools layer is the integration surface for real inventory, order systems, and CRM.
- Embeddings are pre-computed once at startup → no embeddings API in the hot path.
- The agent loop hard-caps at 8 tool iterations with a graceful fallback message.

---

## What got cut for the 48-hour window

- Live PartSelect scraping at request time
- Image vector search ("find me a part that looks like this")
- Multi-language support
- Per-user account memory across sessions
- Token streaming (the backend SSEs *text_delta* events but doesn't stream sub-token; live agent emits one text block per Sonnet response. Easy upgrade with `client.messages.stream()`.)

## What I would add next

- Tool-call evals as CI: the 12 test scenarios in `instalily-prep/docs/TEST_SCENARIOS.md` become a regression suite on every PR
- Feedback loop: any `unknown_model` / `unknown_part` verdict logs a corpus gap that the data team can fill
- Progressive card streaming (cards already arrive as tools complete; UI could animate them in)
- A/B-able prompt variants via config without code changes
- An eval harness that scores the live agent against the mock baseline

---

## Submission contents

- This repo (source)
- Loom walkthrough (see `instalily-prep/docs/LOOM_SCRIPT.md` for the script)
- Slide deck (see `instalily-prep/docs/SLIDE_DECK.md` for the outline)

Built by Michael Burns · June 2026 · Instalily 2nd-round case study.
