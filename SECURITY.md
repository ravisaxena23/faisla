# Security and privacy

Faisla handles other people's private messages, so treat a leak as the worst bug.

**What it protects**
- Chats stay in memory for one request. Nothing is stored or logged.
- With the offline rules, nothing leaves the computer.
- With Gemini, names, phone numbers and emails are replaced first. The rest of the
  text does go to Google. Unrecognised nicknames go too.
- Only `127.0.0.1` and `localhost` can open the app.

**What it does not do**
- There is no login or rate limit. Do not expose it to a network.
- It cannot know whether the group agreed to have its chat read. Ask them.

**Report a problem:** use GitHub's private vulnerability reporting (Security tab), once
the owner has turned it on. Never attach a real chat. Past findings: `docs/REVIEW.md`.
