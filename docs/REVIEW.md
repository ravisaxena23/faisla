# Code and security review, 22 December 2026

Done by Claude (Opus 5.6) on its own first version, so it is not an independent review.
Every problem listed was reproduced before it was fixed. Tests are in
`tests/test_review_fixes.py` under the same numbers.

## Found and fixed

| # | Severity | Problem | Fix |
|---|---|---|---|
| R1 | **High** | A member who never wrote was not counted. The draft could say "Sab ok hai. Book karein?" without them | Read who was added and who left, and require the real group size before "ready" |
| R2 | **High** | A two-year export mixed the last trip's budgets and places into this one | Look back 60 days by default and say what was ignored |
| R3 | **High**, privacy | Names saved as "~ Asha", surnames, names in Hindi and some @mentions reached Gemini | Hide each part of a name, with Hindi-aware word edges |
| R4 | Medium | iPhone system lines were read as messages, and the group's name as a person | Detect the hidden mark iPhone adds |
| R5 | Medium | A huge number, the year 9999 or an HTML reply from Gemini crashed the request | Bounded patterns and clear errors |
| R6 | Medium, security | One long message could hang the app: 40,000 spaces took 64 seconds | Collapse spaces and bound the patterns |
| R7 | Low | "Goa" matched inside "goals" | Whole-word match |
| R8 | Medium, security | Any `Host` was accepted, so another website could reach the app through DNS rebinding. No page policy | Local hosts only, strict content policy, no caching |
| R9 | Medium, cost | A large chat could trigger about 200 Gemini calls | Limit of 1,000 messages |

## Checked, nothing found

- **Injected HTML:** a chat with an `<img onerror>` tag shows as plain text in Chrome.
- **Known vulnerable packages:** `pip-audit` found none on Python 3.13 on this date. Python 3.9 support was
  added later and is different: see `SECURITY.md`.
- **Bandit:** no findings in `faisla/`.
- **Keys and phone numbers in git history:** none found by pattern search.
- **Key handling:** the Gemini key goes in a header, never in a URL or an error message.

## Still open

- A yes read as a no is not caught (0 of 16). See `docs/EVALS.md`.
- A false or mistaken price from any member is believed. Its message is one tap away.
- Nicknames that match no part of a member's name still reach Gemini.
- Gemini has been run live on one chat only, so prompt quality is mostly unknown.
- There is no login. Keep the app on your own machine.
