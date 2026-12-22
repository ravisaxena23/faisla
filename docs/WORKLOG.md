# Work log

What was done, by whom, and what was learned. Newest first. Add an entry after each session.
Commits hold the detail.

## 22 Dec 2026, session 3: easier ways in

- **Asked by:** Ravi, who wanted a direct connection. **Work by:** Claude (Opus 5.6).
- Demo run showed a confirmed budget as "changed". Fixed.
- Added messages copied from WhatsApp Web, dropping a file, and a Telegram group bot.
- **Decided against:** an agent reading WhatsApp Web. Reasons are in `docs/DESIGN.md`.
- **Learned:** Telegram gives the real group size, so the bot does not have to ask for it.
- Added `start.py`, a terminal version of the bot and `docs/TESTING.md`, so anyone can test locally.
- Lowered the Python needed from 3.11 to 3.9, because 3.9 is what Ravi's Mac has from Apple.
- First setup on a real Mac finished on Python 3.9.6.
- First added a saved key in `.env`. Ravi asked for the key on the page instead, so that was replaced:
  Gemini, Claude or GPT, own key, model list from the provider, forgotten on refresh.
- Ravi's first live Gemini run kept loading with no result. The code could wait up to 12 minutes in
  silence. Now one question gets 75 seconds, the page counts and has a Stop button, the terminal shows
  each call, and Gemini 3 and later are asked to think less.
- Gemini 3.8 Flash then timed out at 75 seconds on the 20-message sample. Claude first blamed an old copy
  of the app and was wrong. Developers have reported the same slowdown with structured replies since late
  November 2026, so the default is now 3.6 Flash: https://discuss.ai.google.dev/t/207979
- The page now notices an old copy of the app, and the time limit covers the whole run.
- **First live result:** Gemini 3.5 Flash-Lite read the sample in 12.9 seconds, got the joke right and missed
  three facts. Details in `docs/EVALS.md`. Image models are now left out of the model list.
- Published on GitHub. The first runs were red for two reasons outside the code: the newest Ubuntu image has no Python 3.9, and GitHub had no free Mac. The image is now fixed at 24.04, and the Mac check, which passed on `b0fda8d`, runs weekly or by hand. The README now leads with the problem, the design, the results and the limits.
- **Not done:** scoring any model on the evals, Claude or GPT with a real key, a run in a live Telegram group, or a copy from a live WhatsApp account.

## 22 Dec 2026, session 2: review and team setup

- **Asked by:** Ravi. **Work by:** Claude (Opus 5.6).
- Tried to break the first version and confirmed nine problems. Fixed in `1bbeb68` and `2b2b8be`.
- Set up `AGENTS.md`, make targets, the private-data scan and CI in `b83b18a`.
- **Learned:** passing tests hid the worst bug. Every test chat had only people who had
  spoken, so nobody noticed that silent members were missing.
- **Not done:** live Gemini run, independent review, CI on GitHub (written, not yet run there).

## 22 Dec 2026, session 1: first version

- **Asked by:** Ravi, who chose the problem and the track. **Work by:** Claude (Opus 5.6).
- Rules and design, then reader, verifier, ledger, planner, extractors, evals and page:
  `4bd250d` to `f79f56f`.
- **Learned:** the evals found a date bug that unit tests had missed.
- Detail: `docs/ai-sessions/2026-12-22-first-build.md`.
