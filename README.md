# Faisla

*Faisla* means "decision". It reads a WhatsApp group's exported chat and works out
what the group has agreed, who still has to answer and what is in the way. Every
fact links to the message it came from.

**The problem:** a group trip gets argued out over hundreds of Hinglish messages.
Budgets, dates and vetoes are all in there, people change their minds, and nobody
can say what was decided.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
uvicorn faisla.app:app
```

Open http://127.0.0.1:8000 and choose **Use sample chat**. This works offline.

To read chats with Gemini, set a key before starting:

```bash
export GEMINI_API_KEY=...        # GEMINI_MODEL is optional, default gemini-3.8-flash
```

## How it works

1. **Read** the Android or iPhone export.
2. **Hide** names, phone numbers and emails.
3. **Extract** claims such as "P3's budget is 15,000, message 42" with Gemini or offline rules.
4. **Verify** each claim against the message it cites. Gemini gets one retry for failures.
5. **Settle** changes of mind: the latest word wins, and nobody can overrule a person's own words.
6. **Plan** in ordinary code, then draft a message for the group. Nothing is sent.

The model never decides anything. See [docs/DESIGN.md](docs/DESIGN.md).

## What does not work yet

- The verifier cannot tell a yes from a no (0 of 16 caught). See [docs/EVALS.md](docs/EVALS.md).
- Gemini has been tested only against a fake server.
- The offline rules miss sarcasm and mixed sentences, and know only 18 places.
- Nicknames that match no member name are sent to Gemini as they are.
- Voice notes, photos and polls are skipped. The page says how many.
- It treats a quoted cost as the whole trip cost.
- It is a local app with no login. Do not put it on the internet as it is.

## Tests

```bash
pytest -q
python -m evals.run --extractor rules --details
python -m evals.attack
```

How AI was used: [AI_USAGE.md](AI_USAGE.md).
