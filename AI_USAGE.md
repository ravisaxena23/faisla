# How AI was used

## Tools and models

| Tool | Model | Used for |
|---|---|---|
| Claude app | Claude Opus 5.6 | Design, code, tests, evals and docs |
| Gemini API | gemini-3.8-flash (default) | Reads the chat inside the product. Not run live yet |

No MCP servers or other integrations are configured in this repo.

## Who did what

- **Ravi:** set the brief, chose the Engineer track and chose this problem from four options.
- **Claude:** wrote the design, all the code, tests, eval chats, docs and the review so far.
- **Hand-written code:** none yet. Update this line when that changes.

## Workflow

1. Rules (now in `AGENTS.md`) and design first, before any code.
2. One layer at a time: reader, privacy, verifier, ledger, planner, extractors, evals, page.
3. Tests with each layer, then an eval across the whole pipeline.
4. A commit per step. Commits written by AI carry a `Co-authored-by: Claude` trailer.

## Where a person changed the plan

- Ravi asked for a direct connection, so live groups and copied messages were added.
- Ravi asked for an agent that reads WhatsApp Web. Claude declined because WhatsApp bans it, and built
  hand copying and the Telegram bot instead.

## Where AI got it wrong

| Mistake | How it was found | Fix |
|---|---|---|
| Phone masking turned "10000-15000" into `[phone]`, losing the budget | Review, then a failing test | Narrower pattern |
| The amount reader took the 1 in the alias "P1" for a price | Unit test | Boundary check |
| A careless edit to that check was committed with a test failing | Next test run | Fixed in the following commit, left in the history |
| "25 se 29 free" was dropped unless a month was named | Eval: the plain case missed both dates | Regex grouping, plus tests |
| "Farhan ka budget 15k" was credited to the sender | End-to-end test on the sample chat | Read who the fact is about |
| Members who never wrote were left out, so a plan could look agreed | Code review with hostile chats | Real group size needed. Eight more findings are in `docs/REVIEW.md` |

The Gemini request format was taken from Google's current docs, not from the
model's memory.

## How the output was checked

- Unit tests, including eleven kinds of false claim the verifier must reject.
- `evals/run.py`: precision and recall on nine labelled chats.
- `evals/attack.py`: corrupts correct claims and counts what gets through.
- A code and security review that reproduced each problem before fixing it. It was done by the same AI.
- The page was opened in Chrome at desktop and phone widths, and given a chat with HTML in it.

**Not checked:** live Gemini output, real chats, and anything labelled by a person
other than the AI that wrote the code.

## Session history

`docs/ai-sessions/` has the prompts and key decisions. It is a written record, not
a raw export from the tool.
