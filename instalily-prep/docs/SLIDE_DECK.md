# Slide deck outline — PartSelect Agent (8 slides)

Build in Google Slides or Keynote with a teal/yellow PartSelect-styled theme. Keep text minimal; the Loom video does the talking.

---

## Slide 1 — Title

- **PartSelect Agentic Chat Assistant**
- Subhead: Refrigerator + Dishwasher · Case Study Submission
- Your name, date, "Instalily — 2nd round"
- Small PartSelect-style wordmark, NOT their logo.

---

## Slide 2 — The problem & approach

Two-column.

Left:
- Scoped chat for refrigerator + dishwasher parts on PartSelect
- Must: install help, compatibility, troubleshooting, order/cart, scope discipline
- Must avoid: hallucinated compatibility, off-topic engagement, broken links

Right:
- Agentic, not single-shot RAG
- Tool-calling loop (Anthropic Messages API)
- Deterministic tools over a curated data layer
- Two-layer scope filter (Haiku gate + system prompt)
- Card-rendering protocol that keeps the LLM out of UI

---

## Slide 3 — Architecture diagram

Use a clean three-tier diagram (mermaid screenshot is fine):

```
[Frontend / React (CRA template, restyled)]
        │  POST /api/chat (SSE stream)
        ▼
[Backend / FastAPI]
   ├── Guardrail (Haiku scope pre-check)
   ├── Agent loop (Sonnet 4.6, tool-use)
   ├── Tools layer (7 deterministic tools)
   └── SSE emitter (text deltas + status + cards)
        │
        ▼
[Data layer]
   ├── parts.json → SQLite (structured lookups)
   ├── Vector index (FAISS, built at build time)
   └── symptom_guides.json
```

Caption: "Three layers. The agent never touches the data layer directly — only through tools."

---

## Slide 4 — The seven tools

Single column, monospace:

| Tool | Purpose |
|---|---|
| `search_parts` | Hybrid search: exact PS/MPN match → semantic |
| `get_part_details` | Full part record by PS or MPN |
| `check_compatibility` | **Deterministic** part × model lookup — 4 explicit states |
| `diagnose_issue` | Symptom → ranked causes → candidate parts |
| `get_installation_info` | Difficulty, time, steps, video |
| `get_order_status` | Order by ID (mock) |
| `manage_cart` | Add / remove / view (session-scoped) |

Pull quote: "Every factual claim is grounded in a tool result. `check_compatibility` is the single most important hallucination guard."

---

## Slide 5 — The hallucination-resistance story

The crux design decision.

**Problem:** "Is this part compatible with my WDT780SAEM1?" — LLMs hallucinate yes confidently.

**Design:**
- The model is forbidden by system prompt from asserting compatibility without `check_compatibility`.
- `check_compatibility` returns one of `compatible | not_compatible | unknown_model | unknown_part`.
- "Unknown" states are surfaced honestly: "I don't have data on that model — please double-check."
- The pronoun ("this part") resolves from conversation history.

**Bonus:** PS11752778 is a refrigerator part; WDT780SAEM1 is a dishwasher. The honest answer is *no*. The agent gets it right.

---

## Slide 6 — Extensibility

Three axes:

1. **More appliance categories** — add an enum value, load more curated data. Tool schemas don't change.
2. **More tools** — registry entry + function = ~20 lines. Examples: `find_local_repair_tech`, `schedule_install_call`, `check_warranty`.
3. **Production data** — the scraper that built `parts.json` is in the repo. Swap to event-driven crawling (Bright Data, ScrapingBee) for full catalog. Embedding store goes from local FAISS to Pinecone behind the `SearchIndex` interface.

Scaling notes:
- Backend is stateless; session state in Redis in prod.
- Embeddings pre-computed at build time → no embeddings API in the hot path.
- Tool layer is the integration surface for inventory, orders, CRM.

---

## Slide 7 — What got cut, what's next

**Cut for the 48-hour window:**
- Live scraping at request time
- Image vector search ("find parts that look like this")
- Multi-language support
- Per-user account memory across sessions

**Next milestones:**
- Tool-call evals as CI (10-scenario regression on every PR)
- Feedback loop: "unknown" compatibility answers flag corpus gaps
- Progressive card streaming (cards appear as tools complete, not at the end)
- A/B-able prompts via config without code changes

---

## Slide 8 — Thank you

- Repo link
- Loom link
- Email
- "Happy to do a deep dive on any design decision."

---

## Design notes

- Brand colors: sample from PartSelect's live site — looks like a teal/dark-teal primary with a yellow accent. Confirm exact hex when you do your 20-minute site visit.
- Font: clean sans-serif (Inter, Helvetica, or system).
- Don't use any actual PartSelect images or trademarked assets — describe rather than copy.
- Code samples in Fira Code or JetBrains Mono.
- One diagram per slide max. White space is your friend.
