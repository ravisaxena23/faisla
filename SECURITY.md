# Security and privacy

Faisla handles other people's private messages, so treat a leak as the worst bug.

**What it protects**
- On the page, a chat stays in memory for one request. Nothing is stored or logged.
- The Telegram bot keeps messages in memory for up to 14 days, only for groups on its list. `/forget` clears them.
- The bot says what it reads and where text goes when it joins a group or gets `/start`.
- With the offline rules, nothing leaves the computer.
- **Your own key:** it stays in the browser tab's memory, passes through the app on this computer
  and goes to the provider you chose. It is not saved or logged. Refreshing forgets it.
- With Gemini, Claude or GPT, names, phone numbers and emails are replaced first. The rest of the
  text does go to that company. Unrecognised nicknames go too.
- Only `127.0.0.1` and `localhost` can open the app.

**What it does not do**
- The page has no login or rate limit. Do not expose it to a network.
- Telegram bot chats are not end-to-end encrypted. Anyone in the group can use `/forget`.
- Anyone holding the bot token can read what the bot reads. Keep it in `.env`.
- It cannot know whether the group agreed to have its chat read. Ask them.

**Python 3.9:** Faisla runs on it because many Macs have only that, but it gets older packages
with known flaws. On 22 December 2026 `pip-audit` listed five for Starlette and two for AnyIO
among the packages the app runs on. Faisla does not use the affected features, except one that
matters only on Windows, so `start.py` asks for 3.10 there. It is fine for a local try-out. Use
3.10 or newer for anything longer. The same check on Python 3.13 found nothing.

**Report a problem:** use GitHub's private vulnerability reporting (Security tab), once
the owner has turned it on. Never attach a real chat. Past findings: `docs/REVIEW.md`.
