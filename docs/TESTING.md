# Test Faisla on your own computer

You need Python 3.9 or newer, or 3.10 on Windows ([download](https://www.python.org/downloads/)). Many Macs already
have it: `python3 --version` shows yours. No API key,
no Telegram account and no real chat. The first run needs the internet and takes about a minute.

Open a terminal in the `faisla` folder. On Windows, type `py` instead of `python3`.

## 1. The web page (2 minutes)

    python3 start.py

On a Mac you can double-click `start.command` instead. If macOS blocks it, use the command.

Your browser opens. If not, use the address shown in the terminal.

| Do this | You should see |
|---|---|
| Click **Use sample chat** | "Not agreed yet", Manali, 26 to 30 Dec, ₹14,500 |
| Click Dev's **₹13,000** | His message, and the older ₹18,000 one |
| Look at Farhan | "Said by someone else" and two answers missing |
| Copy the lines below, then click **Add copied messages** | "Everyone has agreed", ₹12,800 |

```
[9:01 pm, 15/12/2026] Farhan: Manali 12,800 per person padega, sasta hotel mil gaya
[9:03 pm, 15/12/2026] Farhan: mera budget max 15k hai
[9:04 pm, 15/12/2026] Farhan: 25 se 31 free hu
[9:05 pm, 15/12/2026] Farhan: Manali done
```

## 2. The group bot, without Telegram (2 minutes)

    python3 start.py chat

Press Enter for 3 people, then type `example`. The first `/faisla` shows a budget problem and a
missing person. The second says everyone agrees. Now write your own lines, such as
`Dev: budget max 9k`, then `/faisla`. `/why` shows who said what.

## 3. Every automatic check (1 minute)

    python3 start.py test

It ends with "Everything passed."

## 4. A model with your own key (optional)

On the page, set **Reader** to Gemini, Claude or GPT, paste your key and press **Use key**. Pick a
model and click **Find the decision**. Refresh: the key is gone. Your provider may charge a little.
Use the sample chat for this, not a real one.

## Try to break it

These are known to fail. More are listed in the README.

- A joke: `Asha: haan haan mera budget toh 5 lakh hai 😂`
- Two places in one line: `Asha: Goa nahi, Manali theek hai`

Found something new? Open an issue with a short **invented** chat, what you saw and what you
expected. Never post a real chat.

## If it does not start

| Message | Fix |
|---|---|
| "needs Python ... or newer" | Install it from the link above and run the command again |
| "Could not install the packages" | Check the internet connection, or a company proxy |
| The browser blocked the clipboard | Paste into the box and click **Find the decision** |
| "Not Found" after an update | Stop the app with Ctrl+C, start it again and refresh the page |
| A model takes long | It gives up after 75 seconds a question, or 150 in all. The terminal shows what each call did |
| Something else | Delete the `.venv` folder and run the command again |
