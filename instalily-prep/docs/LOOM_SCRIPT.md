# Loom video script — PartSelect Agent (target: 5–7 minutes)

## Setup before recording

- Browser at 1280×800, dev server running, no extensions visible.
- Two tabs: (1) the chat UI at localhost:3000, (2) VS Code with the backend repo open.
- Slide deck open in a third tab (or as PDF) for the architecture diagram and extensibility slide.
- Mic check; close Slack/email notifications.
- Have a model number on a sticky note for query #2 (WDT780SAEM1) — easier than retyping.

## Structure (timing in parentheses)

### 0:00 – 0:30  Hook + framing

> "Hi Iris and team — this is Michael. I built an agentic chat assistant for PartSelect scoped to refrigerator and dishwasher parts. I want to walk you through three things: how it handles the canonical queries, the design decisions I made for accuracy and extensibility, and where I'd take it next. Let's dive in."

Cut to the UI landing on the empty state with the branded header and three suggested-prompt chips.

### 0:30 – 1:30  Query #1 — Install a specific part

Click the chip "How can I install part number PS11752778?"

While it streams, narrate:

> "Notice the tool status chips above the response — 'Looking up part…', 'Getting installation steps…'. That's the agent calling two tools: get_part_details and get_installation_info. Everything in the response is grounded in those tool results — no LLM guessing on prices or steps."

When the product card renders:

> "The card here is rendered from a separate SSE event, not from text. The model never generates URLs or image links in prose, which means I can't get hallucinated broken links in a demo."

### 1:30 – 3:00  Query #2 — Compatibility, in conversation context (the moneyball)

In the SAME conversation, type:

> "Is this part compatible with my WDT780SAEM1 model?"

Pause and explain BEFORE hitting enter:

> "This is the most interesting query in the deck. Notice I'm saying 'this part' — no part number. The agent has to resolve the pronoun from conversation history. Also: PS11752778 is a refrigerator door bin. WDT780SAEM1 is a Whirlpool *dishwasher*. The honest answer is no. Most LLMs hallucinate yes here because the prompt sounds confident. Let's see what happens."

Hit enter. Show the check_compatibility status chip → red ✗ badge → response.

> "Three things to notice. One — it pulled PS11752778 from history correctly. Two — it called the check_compatibility tool, which is a deterministic lookup, not an LLM judgment. The system prompt forbids asserting compatibility without that tool. Three — the verdict is clearly stated in the first sentence, and the badge on the card shows the same."

Open `tools/compatibility.py` briefly:

> "Here's the lookup. It returns one of four states: compatible, not_compatible, unknown_model, unknown_part. Unknown states are surfaced honestly so the agent fails gracefully instead of guessing."

### 3:00 – 4:00  Query #3 — Open-ended diagnosis

Click the chip "The ice maker on my Whirlpool fridge is not working. How can I fix it?"

> "This is the troubleshooting flow. The agent calls diagnose_issue, which returns a ranked guide from a curated symptom corpus — bail arm, water supply, filter, inlet valve, optic boards, then the ice maker assembly. For each cause it suggests a check the customer can perform, and surfaces specific candidate parts as cards."

Point to the cards:

> "Real parts from the catalog — water filter, water inlet valve, ice maker assembly, optic boards. The agent also asks for the model number to narrow down which one to recommend. That's the value-add over a static FAQ page."

### 4:00 – 4:45  Scope filter demo

Type: "What's the weather today?"

> "Two-layer scoping. A Haiku model classifies every message as in-scope, out-of-scope, or ambiguous before the main agent runs. Out-of-scope returns a canned one-line deflection — saves tokens, guarantees compliance. The main agent has the same scope rule as a fallback. Cheap, defense-in-depth."

Open `agent/guardrail.py` briefly to show the Haiku call. Also show the SYSTEM_PROMPT scope block in `agent/prompts.py`.

### 4:45 – 5:30  Architecture tour

Cut to slide 2 (architecture diagram).

> "Frontend is the CRA template you provided, restyled. Backend is FastAPI streaming SSE. The agent loop is a standard Anthropic tool-use pattern, capped at eight iterations. Tools are pure functions over a data layer — parts.json compiled into SQLite plus a local vector index over part descriptions and symptom guides. No embeddings API in the hot path; everything's pre-computed at build time."

> "The tools layer is where the architecture earns its keep. Each tool is deterministic, unit-testable, and JSON-only. The LLM never touches the data layer directly."

### 5:30 – 6:30  Extensibility — what reviewers want to hear

Cut to slide 6 (extensibility).

> "Three extension axes I designed for. One: more appliance categories. Add a new enum value and load more data — the tool schemas don't change. Two: more tools. Each tool is a registry entry plus a function — adding 'find_local_repair_tech' is twenty lines. Three: production data. The scraper that built parts.json is in the repo as the extensibility story — full ingestion pipeline would swap to event-driven crawling of PartSelect's catalog with Bright Data or similar."

> "On scaling: stateless backend, session memory in Redis in production, embeddings can swap from local FAISS to Pinecone behind the SearchIndex interface, and the tool layer becomes the integration surface for inventory APIs and order systems."

### 6:30 – 7:00  What I'd cut, what I'd add, sign off

> "What I cut to ship: live PartSelect scraping at request time, image vector search, multi-language. What I'd add next: tool-call evals as CI, a feedback loop where compatibility 'unknown' answers train the corpus, and streaming the cards progressively as tools complete instead of in one final event."

> "Source code is in the repo, README has the full architecture write-up, and the slide deck has these diagrams. Thanks — happy to dig into any of this on a follow-up call."

## Tips during recording

- Don't read the script. Bullet points only on a second monitor.
- After each query lands, pause two seconds before talking — gives the viewer time to read.
- Click slowly. Reviewers are pausing the video.
- If you fumble a take, restart that section — don't apologize on camera.
- One full take + two-section retakes is faster than ten partial takes. Use Loom's trim feature.
- Export at 1080p. Keep video under 7 minutes; aim for 5:30–6:30.
