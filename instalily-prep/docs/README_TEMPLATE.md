# PartSelect Agentic Chat Assistant

Case study submission for Instalily — June 2026. A scoped chat agent for refrigerator and dishwasher parts on PartSelect.com.

> **TL;DR** — agentic tool-calling loop (Anthropic Sonnet 4.6), deterministic compatibility lookups, two-layer scope filter, streaming SSE backend, restyled React frontend. Handles the three canonical case-study queries plus 9 edge cases including a two-turn pronoun-resolution compatibility check.

---

## Quick start

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # add your ANTHROPIC_API_KEY
python data/build_db.py
uvicorn app:app --reload --port 8000

# 2. Frontend (in another terminal)
cd frontend
npm install
npm start  # opens localhost:3000
```

Then try one of the suggested prompts on the empty state, or:

- `How can I install part number PS11752778?`
- `Tell me about part PS11752778.` → `Is this part compatible with my WDT780SAEM1 model?`
- `The ice maker on my Whirlpool fridge is not working. How can I fix it?`

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│ Frontend / React (CRA template, restyled)              │
│  - Streaming chat UI, suggested-prompt chips           │
│  - Product cards with compatibility badges             │
│  - Cart drawer                                         │
└──────────────────────────┬──────────────────────────────┘
                           │ POST /api/chat (SSE stream)
                           │   • text/delta events (token-by-token)
                           │   • status events (tool currently running)
                           │   • cards event (deduped part objects)
┌──────────────────────────┴──────────────────────────────┐
│ Backend / FastAPI                                      │
│  ┌─ Guardrail (Haiku, scope pre-classifier) ─────┐    │
│  │  in_scope | out_of_scope | ambiguous          │    │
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
│  - parts.json → SQLite (structured lookups)             │
│  - symptom_guides.json (troubleshooting corpus)         │
│  - Local FAISS vector index (built at startup)          │
│  - orders.json (mock)                                   │
└─────────────────────────────────────────────────────────┘
```

---

## Why this design

### Compatibility is deterministic, not LLM-judged
`check_compatibility(part, model)` is a database lookup, not an LLM call. It returns one of four explicit states: `compatible | not_compatible | unknown_model | unknown_part`. The system prompt forbids asserting compatibility from memory. This is the single most important hallucination guard — and it's the place a reviewer will probe hardest. Demo this on PS11752778 (refrigerator part) × WDT780SAEM1 (a dishwasher): the honest answer is `not_compatible`, and the agent says so.

### Cards protocol keeps the LLM out of UI rendering
Tool results carry full part payloads (name, PS#, price, image, URL). The backend dedupes parts from a turn and emits them as a separate SSE `cards` event. The frontend renders cards from that event, not from text. The agent never generates URLs or image links in prose — eliminating broken/hallucinated link risk in the demo.

### Two-layer scope filter
A cheap Haiku call classifies each user message as `in_scope | out_of_scope | ambiguous` before the main agent. Out-of-scope short-circuits with a canned one-line deflection (saves Sonnet tokens and guarantees compliance). The main agent's system prompt has the same scope rule as a fallback. Cheap, defense-in-depth.

### Conversation context via standard message history
"This part" resolves from message history through standard Anthropic Messages API. No retrieval-based hack. The two-turn pronoun test in the demo proves this works.

### Vector index built at build time, not at request time
Embeddings for part descriptions + symptom guides are computed once during `build_db.py`. Queries hit a local FAISS index. No embeddings API in the hot path. Swap to Pinecone behind the `SearchIndex` interface for production.

---

## Tools

| Tool | Purpose |
|---|---|
| `search_parts(query, appliance_type, brand?, max_results?)` | Hybrid search: exact PS/MPN → semantic over names, descriptions, symptoms |
| `get_part_details(part_number)` | Full record by PS or MPN |
| `check_compatibility(part_number, model_number)` | Deterministic lookup; 4 explicit verdicts |
| `diagnose_issue(appliance_type, symptom, brand?)` | Symptom → ranked causes → candidate parts |
| `get_installation_info(part_number)` | Difficulty, time, steps, video link |
| `get_order_status(order_id)` | Order lookup (mock data) |
| `manage_cart(action, part_number?, quantity?)` | Session-scoped cart |

Each tool is a pure function over the data layer. No LLM calls inside tools. All unit-tested in `tests/test_tools.py`.

---

## Extensibility

- **Adding an appliance category** → enum value + curated data load. Tool schemas don't change.
- **Adding a tool** → registry entry + function. ~20 lines.
- **Production data ingestion** → swap `data/scrape.py` (intentionally a stub here) for an event-driven crawler against PartSelect's catalog. Embeddings store moves to Pinecone behind `SearchIndex`.
- **Scaling** → backend is stateless. Session state moves to Redis. Tools layer is the integration surface for inventory, orders, CRM.

---

## What got cut for the 48-hour window

- Live PartSelect scraping at request time
- Image vector search ("find a part that looks like this")
- Multi-language support
- Cross-session user memory

## What I would add next

- Tool-call evals in CI (10-scenario regression on every PR)
- Feedback loop: `unknown_*` verdicts flag corpus gaps automatically
- Progressive card streaming (cards appear as tools complete, not at end-of-turn)
- A/B-able prompts via config without code changes

---

## Test scenarios

See `docs/TEST_SCENARIOS.md` for the 12 scenarios run before submission, including:
- The three canonical queries
- Two-turn pronoun-resolution compatibility (PS11752778 + WDT780SAEM1)
- Unknown model / unknown part graceful failures
- Off-topic deflection (washer, weather, code, prompt injection)
- Purchase flow end-to-end

Run with: `pytest backend/tests/test_scenarios.py`.

---

## Repo layout

```
backend/
  app.py                 # FastAPI + SSE
  agent/
    loop.py              # tool-calling loop
    prompts.py           # SYSTEM_PROMPT
    guardrail.py         # Haiku scope pre-classifier
  tools/
    registry.py          # tool schemas + dispatch
    parts.py             # search_parts, get_part_details, get_installation_info
    compatibility.py     # check_compatibility
    diagnosis.py         # diagnose_issue
    orders.py            # get_order_status
    cart.py              # manage_cart
  data/
    parts.json           # curated catalog (25 parts)
    symptom_guides.json  # 15 troubleshooting guides
    orders.json          # 7 mock orders
    build_db.py          # parts.json → SQLite + FAISS
  tests/
    test_tools.py
    test_scenarios.py
frontend/                # CRA template, restyled
```

---

## Submission contents

- This repo (source)
- Loom walkthrough: `[link]`
- Slide deck (PDF): `[link]`

Built by Michael Burns · June 2026 · Instalily 2nd-round case study.
