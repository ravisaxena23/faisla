# Contributing

To try Faisla first, follow `docs/TESTING.md`.

To change it, you need Python 3.11 or newer, `make` and git. You do not need an API key.

    make setup && make check && make run

1. Pick a task from `docs/BACKLOG.md`.
2. Read `AGENTS.md`. The rules are the same for people and AI tools.
3. Make a branch. For a bug, write the failing test first.
4. Run `make check` and `make eval`, then open a pull request.

**Never use a real chat** in a test, issue, commit or AI tool. Write a short one with
invented names. `make setup` installs a check that blocks keys, phone numbers and exports.

**Using AI is welcome.** Say what it wrote and what you corrected. You are responsible for
code you submit and should be able to explain it.
