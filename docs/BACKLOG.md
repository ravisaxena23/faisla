# Backlog

Each task can be done alone. "Done when" is what a reviewer will check.

## Next

**B1. Score Gemini, Claude and GPT on the evals** with `python3 start.py score`. Needs keys. No code to begin with.
Done when: real output is in `docs/EVALS.md`, and each miss is explained.

**B2. Catch a yes read as a no.** Start in `verify.py` and `evals/attack.py`. One option is a second
model call that sees only the quote and answers for, against or unclear.
Done when: "yes turned into no" is well above 0 of 16, all 28 correct claims are still kept, and the extra cost is recorded.

**B3. Labels from a person.** Someone who did not write the code labels at least five new chats.
Done when: `docs/EVALS.md` reports them separately.

**B10. Run the bot in a real Telegram group** with people who agreed to it.
Done when: what broke is written in `docs/WORKLOG.md`, with an eval case for each misread message.

## Good first tasks

**B4. Nicknames.** Let the user say "Bunty is Asha" before the chat is read. Files: `privacy.py`, `static/`.
Done when: a test shows the nickname never reaches a fake provider.

**B5. Votes and places in Hindi script** in the rules extractor. File: `extract/rules.py`.
Done when: a new eval case passes and no other case gets worse.

**B6. WhatsApp polls.** Exports list options and vote counts, but not who voted.
Done when: the page shows the poll and still asks each person.

**B7. Split message.** "Goa nahi, Manali theek hai" is read as no to both.
Done when: case `08_two_places` has no wrong claims.

## Later

- B8. Read only new messages since the last run. Needs a decision about storage and privacy.
- B9. Run chunks in parallel for long chats, within each provider's limits.
