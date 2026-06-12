# Instalily case-study prep folder

Everything in here is pre-flight work that does **not** require opening the portal link. The 48-hour clock only starts when you click `portal.instalily.ai/case-study/yvXnGWECp3`.

## Start here

**[docs/PRE_FLIGHT_CHECKLIST.md](docs/PRE_FLIGHT_CHECKLIST.md)** — what to do before clicking the link, then your hour-by-hour budget for the 48 hours after.

## Already built

| Path | What it is |
|---|---|
| `../CLAUDE.md` | The contract Claude Code reads when you start execution. Lives in the parent dir already. |
| `data/parts.json` | 25-part catalog seeded with verified data for PS11752778, WDT780SAEM1-compatible parts, and Whirlpool ice maker repair parts |
| `data/symptom_guides.json` | 15 troubleshooting guides for refrigerator + dishwasher |
| `data/orders.json` | 7 mock orders for the cart/order-status flow |
| `docs/TEST_SCENARIOS.md` | 12 test scenarios including the two-turn pronoun compatibility test |
| `docs/LOOM_SCRIPT.md` | 5–7 minute walkthrough script with cues |
| `docs/SLIDE_DECK.md` | 8-slide outline |
| `docs/README_TEMPLATE.md` | Drop-in README for the final repo |
| `docs/BRANDING.md` | Template to fill in during your 20-min PartSelect site visit |

## Once you click the portal link

1. Download case-study materials, `git clone` the template repo.
2. Copy `../CLAUDE.md` to repo root.
3. Copy `data/*.json` to `backend/data/`.
4. Copy `docs/README_TEMPLATE.md` to `README.md` (you'll fill in the blanks at the end).
5. Open Claude Code, say: *"Read CLAUDE.md and execute Phase 1."*
6. After every phase, run scenarios from `docs/TEST_SCENARIOS.md` before moving on.

## Critical reminders

- **PS11752778 is NOT compatible with WDT780SAEM1.** First is a refrigerator part, second is a dishwasher. The honest "no" answer is the demo's hallucination-resistance moment.
- **`check_compatibility` is a database lookup, never an LLM call.** This is in the system prompt — don't let Claude Code refactor it out.
- **Cards render from a separate SSE event.** The model never puts URLs in text. Don't let Claude Code paste image URLs into prompts to "be helpful."
- **Phase 1 is just SSE end-to-end with a hardcoded reply.** Don't let Claude Code skip ahead — if SSE breaks at hour 30, you're done.
