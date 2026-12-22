# Faisla

[![check](https://github.com/ravisaxena23/faisla/actions/workflows/check.yml/badge.svg)](https://github.com/ravisaxena23/faisla/actions/workflows/check.yml)

**Turns an argued-out group chat into a decision you can trace back to the messages.**
*Faisla* is Hindi for "decision".

![Faisla says the Manali plan is not agreed yet, because Dev's limit is below the cost, and shows the two messages behind Dev's budget](docs/img/decision.png)

## The problem

A group trip gets argued out over hundreds of Hinglish messages. Budgets, dates and vetoes are
all in there, but people change their minds, answer for each other or say nothing. Nobody can say
what was agreed.

Asking a model to summarise the chat gives a fluent answer that nobody can check. If it hands one
person's budget to another, or takes silence for a yes, someone books on it.

## The approach: the model proposes, code decides

```mermaid
flowchart LR
  A[WhatsApp export<br>or copied messages] --> B[Parse]
  T[Telegram group] --> C
  B --> C[Hide names<br>and phones]
  C --> D[Extract claims<br>rules, Gemini, Claude or GPT]
  D --> E{Verify against<br>the message}
  E -- one retry --> D
  E --> F[Ledger<br>latest word wins]
  F --> G[Plan]
  G --> H[Decision, open questions,<br>draft message]
  style D fill:#fdf0d5,stroke:#8a5200,color:#17231e
```

Only the highlighted step can use a model. It may return nothing but small claims, each with a
message number and an exact quote. Ordinary code checks every claim, settles changes of mind and
works out the plan, so the same claims always give the same decision.

| Choice | Why | Cost |
|---|---|---|
| Exact quote for every claim | Made-up facts fail a string check | A correct but reworded claim is lost |
| Code writes the plan, not the model | Repeatable, and each step can be tested | More code, fixed claim types |
| Silence is never a yes | A plan is not ready until the whole group has answered | You type in the group size |
| Your own key, kept in the browser tab | No stored key to leak | Paste it again after a refresh |
| No WhatsApp automation | WhatsApp bans it, and it would see every chat | You export or copy by hand |

All decisions, with the alternatives: [docs/DESIGN.md](docs/DESIGN.md).

## Results

**Does the verifier stop a model that gets facts wrong?** Every correct claim is corrupted on purpose.

| Attack | Stopped |
|---|---|
| Made-up quote, wrong amount, wrong place or wrong date | All |
| Fact given to another person | 23 of 25; the other 2 must be confirmed by that person |
| **A yes turned into a no** | **0 of 16** |

**Do the readers find the right facts?**

| Reader | Tested on | Result |
|---|---|---|
| Offline rules | 9 labelled chats | Precision 83%, recall 86% |
| Gemini 3.5 Flash-Lite | 1 live run | Understood a joke the rules got wrong; missed 3 facts the rules found |
| Claude, GPT | Fake servers only | Not measured |

The chats are short, invented and written by the same AI that wrote the code, so these numbers guard
against regressions. They do not prove accuracy on real chats. Method and details: [docs/EVALS.md](docs/EVALS.md).

## Try it

Needs Python 3.9 or newer (3.10 on Windows). No API key, and nothing leaves your computer.

```bash
git clone https://github.com/ravisaxena23/faisla.git && cd faisla
python3 start.py         # opens the page; click "Use sample chat"
python3 start.py chat    # the group bot in your terminal, no Telegram needed
python3 start.py test    # lint, types, tests and evals
```

Then try to break it with [docs/TESTING.md](docs/TESTING.md). Using your own key, a WhatsApp export or a
Telegram group: [docs/USAGE.md](docs/USAGE.md).

## Known limits

- **Meaning is not checked.** A real quote read the wrong way round gets through. This is the top item in
  the [backlog](docs/BACKLOG.md).
- **Little live testing.** One Gemini run, no real chats, and no live Claude, GPT or Telegram run.
- **The rules are a baseline.** They miss sarcasm and mixed sentences, and know 18 places.
- **Nicknames leak.** One that matches no part of a member's name reaches the model as it is.
- **Photos, voice notes and polls are skipped.** The page says how many.
- **Local only.** There is no login. Do not put it on the internet as it is.

## Find your way around

| Path | What it is |
|---|---|
| [`faisla/verify.py`](faisla/verify.py) | The safety core. Start here |
| [`faisla/pipeline.py`](faisla/pipeline.py) | How the steps join up |
| [`evals/`](evals) | Labelled chats, the scorer and the attacks |
| [`tests/test_review_fixes.py`](tests/test_review_fixes.py) | One test for each problem the code review found |
| [`AGENTS.md`](AGENTS.md), [`.claude/`](.claude), [`.cursor/`](.cursor) | Rules and tools for AI assistants |
| [`AI_USAGE.md`](AI_USAGE.md) | What AI wrote, and where it went wrong |
| [`docs/REVIEW.md`](docs/REVIEW.md), [`SECURITY.md`](SECURITY.md) | Review findings, privacy and open risks |
| [`docs/WORKLOG.md`](docs/WORKLOG.md) | What was done and learned, session by session |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to work on it |
