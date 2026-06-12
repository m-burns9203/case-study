# Pre-flight checklist — DO THESE BEFORE OPENING THE CASE STUDY LINK

The 48-hour clock starts the moment you open `portal.instalily.ai/case-study/yvXnGWECp3`. The work below is allowed prep — none of it requires opening that link.

---

## ✅ Already done (in this prep folder)

- `CLAUDE.md` — the contract that drives Claude Code execution (already in `/Users/michaelburns/untitled folder/CLAUDE.md`)
- `data/parts.json` — 25 parts seeded with real data for PS11752778 + WDT780SAEM1-compatible parts + Whirlpool ice maker repair parts
- `data/symptom_guides.json` — 15 troubleshooting guides
- `data/orders.json` — 7 mock orders
- `docs/TEST_SCENARIOS.md` — 12 test scenarios including the two-turn pronoun test
- `docs/LOOM_SCRIPT.md` — 5–7 minute walkthrough script
- `docs/SLIDE_DECK.md` — 8-slide outline

---

## 🔲 To do BEFORE clicking the portal link (1–2 hours)

### 1. Real data verification (20 minutes)
Open the live PartSelect site (NOT the portal) and verify the hard-required entries:
- [ ] Browse to `https://www.partselect.com/PS11752778-Whirlpool-WPW10321304-Refrigerator-Door-Shelf-Bin.htm`
  - [ ] Confirm price → update `parts.json` if different
  - [ ] Save the product image URL → update `image_url`
  - [ ] Save the install video URL if present → update `install_video_url`
  - [ ] Confirm the compatible models list — copy the first 20 exactly
- [ ] Browse to `https://www.partselect.com/Models/WDT780SAEM1/`
  - [ ] Note 3–5 of the most popular parts listed for this model
  - [ ] For each, look up their PS number and check if any are in our `parts.json` — if not, add them
- [ ] Browse to a couple of the ice maker repair parts and confirm prices/images

### 2. Branding (15 minutes)
- [ ] Open PartSelect homepage. Inspect element on the header and grab:
  - Primary teal hex value
  - Yellow accent hex value
  - Header font (looks like a custom sans)
- [ ] Save the brand notes in `docs/BRANDING.md` (template below)
- [ ] Do NOT save their logo image — describe the wordmark style instead

### 3. Tooling setup (15 minutes)
- [ ] Confirm `ANTHROPIC_API_KEY` works: `curl https://api.anthropic.com/v1/messages -H "x-api-key: $ANTHROPIC_API_KEY" -H "anthropic-version: 2023-06-01" -H "content-type: application/json" -d '{"model":"claude-haiku-4-5","max_tokens":10,"messages":[{"role":"user","content":"hi"}]}'`
- [ ] Confirm Python 3.11+ and Node 18+ are installed
- [ ] Confirm `git` is configured (`git config user.email`)
- [ ] Make sure Claude Code is logged in with the Max plan

### 4. Practice the Loom flow (15 minutes)
- [ ] Open Loom, do a one-take dry run reading the script
- [ ] Time it. Aim for 5:30–6:30.
- [ ] Make sure your screen is clean and notifications are off

### 5. Read this whole folder (15 minutes)
Skim each doc so you know what's where when the clock starts.

---

## 🚀 When you click the portal link

1. Download the case study materials.
2. `git clone https://github.com/Instalily/case-study.git partselect-agent`
3. `cd partselect-agent`
4. Copy `/Users/michaelburns/untitled folder/CLAUDE.md` into the repo root.
5. Copy `/Users/michaelburns/untitled folder/instalily-prep/data/` into `backend/data/` (you'll create the backend dir).
6. Open Claude Code in the repo. First message:
   > "Read CLAUDE.md and execute Phase 1: skeleton. Set up the backend FastAPI app at `backend/app.py` with a `/api/chat` SSE endpoint that streams a hardcoded reply, and wire up the React frontend to consume the stream. Verify SSE end-to-end before stopping."
7. After each phase, run the test scenarios in `docs/TEST_SCENARIOS.md` from a REPL before letting Claude Code touch the next phase.

---

## ⏰ 48-hour budget

| Hours | Activity |
|---|---|
| 0–2 | Skeleton (Phase 1): SSE end-to-end, hardcoded reply |
| 2–8 | Data layer (Phase 2): SQLite + vector index + symptom corpus |
| 8–18 | Tools + agent loop (Phase 3): all 7 tools, system prompt, REPL-test 3 canonical queries |
| 18–28 | **SLEEP** (cap your day; you'll write better code rested) |
| 28–34 | Frontend polish (Phase 4): branding, cards, badges, status chips, cart drawer, prompt chips |
| 34–40 | Hardening (Phase 5): full test scenarios pass, README polish |
| 40–44 | Slide deck + Loom recording |
| 44–48 | Buffer (something will break — it always does) |

---

## ⚠️ Pitfalls to avoid

- **Don't skip Phase 1**. Get SSE working with a hardcoded reply before you add tools. If you discover SSE issues at hour 30, you're cooked.
- **Don't let the LLM judge compatibility**. The `check_compatibility` lookup is the deterministic spine. Reviewers will probe this.
- **Don't paste raw URLs into prompts**. The cards protocol is what keeps hallucinated links out.
- **Don't ship without testing the two-turn pronoun scenario**. It's the highest-signal demo.
- **Don't over-engineer extensibility**. Talk about it in the Loom, but don't build it. Shipping > showcasing future work.
- **Don't oversleep your budget**. The Loom recording is where the case study lives or dies — leave time for retakes.
