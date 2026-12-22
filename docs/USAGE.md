# Using Faisla

Start with `python3 start.py`. On a Mac you can double-click `start.command`; on Windows use
`py start.py`. For a guided test with expected results, see [TESTING.md](TESTING.md).

## Use a better reader with your own key

On the page, set **Reader** to Gemini, Claude or GPT and paste your key. The page checks it,
lists the models it can use and suggests a low-cost one. The key is held in that browser tab
only. Refresh, and it is gone. Your provider may charge for use.

To compare models on the evals: `python3 start.py score gemini` (or `claude`, `gpt`). It asks
for the key and does not save it.

Never put a key in a chat, an issue or a commit. If one gets out, delete it at Google and make a new one.

## Get a WhatsApp chat in

- **Export:** in the group, More > Export chat > Without media. Drop the `.txt` on the page.
- **Copy:** open WhatsApp Web, select the messages, copy, then click **Add copied messages**.
  Repeat for more; order and overlap do not matter.

Faisla does not read WhatsApp by itself. [Why](DESIGN.md#decisions).

## Use it live in a Telegram group

1. In Telegram, message @BotFather: `/newbot`, then `/setprivacy` > your bot > **Disable**.
2. Copy `.env.example` to `.env` and add the token. Run `python3 start.py bot`.
3. Tell the group, add the bot, and send `/faisla`. It replies with the group's ID.
4. Put the ID in `TELEGRAM_GROUPS` and run it again.

`/faisla` gives the plan, `/why` shows who said what, `/forget` clears it. The bot sees only
messages sent after it joined and while it is running, or up to a day before it restarts.
