# Faisla

*Faisla* means "decision". It reads a WhatsApp group's exported chat and works out
what the group has agreed, who still has to answer and what is in the way. Every
fact links to the message it came from.

**The problem:** a group trip gets argued out over hundreds of Hinglish messages.
Budgets, dates and vetoes are all in there, people change their minds, and nobody
can say what was decided.

## Run it

You need Python 3.9 or newer (3.10 on Windows). 3.10 or newer is better: see [SECURITY.md](SECURITY.md). No API key is needed.

```bash
python3 start.py         # opens the page; choose "Use sample chat"
python3 start.py chat    # try the group bot in the terminal, no Telegram needed
python3 start.py test    # run every check
```

On a Mac you can also double-click `start.command`.
On Windows, use `py start.py`. For a guided 5-minute test, see [docs/TESTING.md](docs/TESTING.md).

To read chats with Gemini:

```bash
python3 start.py key       # asks for the key and saves it in .env, which git ignores
python3 start.py gemini    # scores Gemini on the evals
python3 start.py           # Gemini can now be chosen on the page
```

Never put a key in a chat, an issue or a commit. If one gets out, delete it at Google and make a new one.

### Get a WhatsApp chat in

- **Export:** in the group, More > Export chat > Without media. Drop the `.txt` on the page.
- **Copy:** open WhatsApp Web, select the messages, copy, then click **Add copied messages**.
  Repeat for more; order and overlap do not matter.

Faisla does not read WhatsApp by itself. [Why](docs/DESIGN.md#decisions).

### Use it live in a Telegram group

1. In Telegram, message @BotFather: `/newbot`, then `/setprivacy` > your bot > **Disable**.
2. Copy `.env.example` to `.env` and add the token. Run `python3 start.py bot`.
3. Tell the group, add the bot, and send `/faisla`. It replies with the group's ID.
4. Put the ID in `TELEGRAM_GROUPS` and run it again.

`/faisla` gives the plan, `/why` shows who said what, `/forget` clears it. The bot sees only
messages sent after it joined and while it is running, or up to a day before it restarts.

## How it works

1. **Read** the Android or iPhone export.
2. **Hide** names, phone numbers and emails.
3. **Extract** claims such as "P3's budget is 15,000, message 42" with Gemini or offline rules.
4. **Verify** each claim against the message it cites. Gemini gets one retry for failures.
5. **Settle** changes of mind: the latest word wins, and nobody can overrule a person's own words.
6. **Plan** in ordinary code, then draft a message for the group.

The model never decides anything. See [docs/DESIGN.md](docs/DESIGN.md).

## What does not work yet

- The verifier cannot tell a yes from a no (0 of 16 caught). See [docs/EVALS.md](docs/EVALS.md).
- Gemini and Telegram have been tested only against fake servers.
- Copying was tested with text in WhatsApp Web's usual layout, not on a live WhatsApp account.
- The offline rules miss sarcasm and mixed sentences, and know only 18 places.
- Nicknames that match no part of a member's name are sent to Gemini as they are.
- An export may not show every member, so you have to enter the group size.
- Voice notes, photos and polls are skipped. The page says how many.
- It treats a quoted cost as the whole trip cost.
- It is a local app with no login. Do not put it on the internet as it is.

## Tests

```bash
make check    # private-data scan, lint, types, tests
make eval     # accuracy, and attacks on the verifier
```

## Work on it

| | |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to start |
| [docs/BACKLOG.md](docs/BACKLOG.md) | Tasks ready to pick up |
| [AGENTS.md](AGENTS.md) | Rules for people and AI tools |
| [docs/REVIEW.md](docs/REVIEW.md) | What the code and security review found |
| [docs/WORKLOG.md](docs/WORKLOG.md) | What was done and learned |
| [AI_USAGE.md](AI_USAGE.md) | How AI was used |
