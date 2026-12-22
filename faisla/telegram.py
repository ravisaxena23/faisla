"""Telegram group bot. Reads a group it was added to and answers when asked.

    python -m faisla.telegram

Messages are held in memory only. They go when they are old, on /forget, and on restart.
"""
from __future__ import annotations

import logging
import os
import sys
import time
from collections import deque
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
from pydantic import BaseModel

from .extract.base import Extractor, ExtractorError
from .extract.llm import PROVIDERS, ModelExtractor
from .extract.rules import RulesExtractor
from .models import Checked, Message
from .parser import tidy
from .pipeline import Result, decide
from .planner import rupees

KEEP_DAYS, KEEP_MESSAGES = 14, 1000
WAIT_SECONDS = 20  # between /faisla answers in one group
HELLO = ("Main Faisla hoon. Main is group ke messages padhta hoon aur /faisla likhne par batata hoon ki trip ka "
         "kya tay hua.\nMessages sirf memory mein rehte hain, {days} din tak. {where}\n"
         "/faisla - ab tak ka plan\n/why - kisne kya kaha\n/forget - sab bhool jao")


class BadToken(RuntimeError):
    pass


class Said(BaseModel):
    tg_id: int
    user: int
    ts: datetime
    text: str


class Group:
    def __init__(self) -> None:
        self.names: dict[int, str] = {}
        self.said: deque[Said] = deque(maxlen=KEEP_MESSAGES)
        self.last_answer = float("-inf")

    def meet(self, user: dict) -> None:
        name = tidy(f"{user.get('first_name', '')} {user.get('last_name', '')}") or f"User {user['id']}"
        others = {n for i, n in self.names.items() if i != user["id"]}
        base, n = name, 2
        while name in others:
            name, n = f"{base} ({n})", n + 1
        self.names[user["id"]] = name

    def drop_old(self, now: datetime) -> None:
        while self.said and self.said[0].ts < now - timedelta(days=KEEP_DAYS):
            self.said.popleft()

    def chat(self) -> tuple[list[Message], list[str]]:
        here = [s for s in self.said if s.user in self.names]
        return ([Message(id=i, ts=s.ts, sender=self.names[s.user], text=s.text) for i, s in enumerate(here, 1)],
                list(self.names.values()))


class Bot:
    def __init__(self, token: str, extractor: Extractor, allowed: set[int], zone: str = "Asia/Kolkata",
                 client: httpx.Client | None = None):
        self._url = f"https://api.telegram.org/bot{token}/"  # holds the token: never print it
        self.client = client or httpx.Client(timeout=60)
        self.extractor, self.allowed, self.zone = extractor, allowed, ZoneInfo(zone)
        self.groups: dict[int, Group] = {}
        self.offset = 0
        self.id = 0
        self.username = ""

    def call(self, method: str, **params):
        try:
            r = self.client.post(self._url + method, json=params)
            data = r.json()
        except (httpx.HTTPError, ValueError):
            raise ConnectionError("Could not reach Telegram.") from None  # the original error shows the token
        if r.status_code in (401, 404):
            raise BadToken("Telegram did not accept TELEGRAM_BOT_TOKEN.")
        if not data.get("ok"):
            raise ConnectionError(f"Telegram refused {method}: {data.get('description', r.status_code)}")
        return data["result"]

    def start(self) -> None:
        me = self.call("getMe")
        self.id, self.username = me["id"], me["username"].lower()
        if not me.get("can_read_all_group_messages"):
            print("Warning: privacy mode is on, so the bot sees only commands. In @BotFather use /setprivacy > "
                  "Disable, then remove the bot from the group and add it again.")

    def poll(self) -> None:
        for u in self.call("getUpdates", offset=self.offset, timeout=30,
                           allowed_updates=["message", "edited_message"]):
            self.offset = u["update_id"] + 1  # move on first, so one bad update cannot repeat forever
            if m := u.get("message"):
                self.on_message(m)
            elif m := u.get("edited_message"):
                self.on_edit(m)

    def on_message(self, m: dict) -> None:
        chat, user, text = m["chat"], m.get("from") or {}, tidy_lines(m.get("text", ""))
        command = self._command(text)
        if chat["type"] not in ("group", "supergroup"):
            if command:
                self.send(chat["id"], "Mujhe apne trip group mein add karo. Main wahan kaam karta hoon.")
            return
        if chat["id"] not in self.allowed:
            if command:  # nothing from this group has been kept
                self.send(chat["id"], f"Ye group abhi allowed nahi hai. Bot ke owner ko ye ID do: {chat['id']}")
            return
        g = self.groups.setdefault(chat["id"], Group())
        for new in m.get("new_chat_members", []):
            if new["id"] == self.id:
                self.send(chat["id"], self.hello())
            elif not new.get("is_bot"):
                g.meet(new)
        if gone := m.get("left_chat_member"):
            g.names.pop(gone["id"], None)
            return
        if not user or user.get("is_bot") or m.get("new_chat_members"):
            return
        g.meet(user)
        if command:
            self.answer(chat["id"], g, command)
        elif text:
            g.said.append(Said(tg_id=m["message_id"], user=user["id"], ts=self._time(m["date"]), text=text))
            g.drop_old(self._time(m["date"]))

    def on_edit(self, m: dict) -> None:
        g = self.groups.get(m["chat"]["id"])
        for s in g.said if g else ():
            if s.tg_id == m["message_id"]:
                s.text = tidy_lines(m.get("text", ""))

    def answer(self, chat_id: int, g: Group, command: str) -> None:
        if command == "start":
            self.send(chat_id, self.hello())
        elif command == "forget":
            g.said.clear()
            self.send(chat_id, "Ho gaya. Is group ke saare messages bhool gaya.")
        elif command in ("faisla", "why"):
            if time.monotonic() - g.last_answer < WAIT_SECONDS:
                return
            g.last_answer = time.monotonic()
            messages, members = g.chat()
            if not messages:
                self.send(chat_id, "Abhi tak koi message nahi padha. Main sirf mere aane ke baad ke messages dekh sakta hoon.")
                return
            try:
                people = self.call("getChatMemberCount", chat_id=chat_id) - 1  # not counting this bot
                r = decide(messages, members, [], self.extractor, days=KEEP_DAYS, people=people)
            except (ExtractorError, ConnectionError) as e:
                self.send(chat_id, f"Plan nahi bana paya: {e}")
                return
            self.send(chat_id, plan_text(r) if command == "faisla" else why_text(r))

    def hello(self) -> str:
        where = (f"Naam aur number chhupa kar text {self.extractor.company} ({self.extractor.name}) ko jaata hai."
                 if isinstance(self.extractor, ModelExtractor) else "Kisi AI service ko nahi jaate.")
        return HELLO.format(days=KEEP_DAYS, where=where)

    def send(self, chat_id: int, text: str) -> None:
        self.call("sendMessage", chat_id=chat_id, text=text[:4000])  # plain text, so nothing is read as markup

    def _command(self, text: str) -> str | None:
        if not text.startswith("/"):
            return None
        name, _, to = text.split()[0][1:].lower().partition("@")
        return name if not to or to == self.username else None

    def _time(self, unix: int) -> datetime:
        return datetime.fromtimestamp(unix, self.zone).replace(tzinfo=None)


def tidy_lines(text: str) -> str:
    return "\n".join(filter(None, (tidy(line) for line in text.splitlines())))


def plan_text(r: Result) -> str:
    return "\n\n".join([r.plan.message, *r.plan.notes])


def why_text(r: Result) -> str:
    text = {m.id: m.text for m in r.messages}
    lines = []
    for p, s in r.ledger.stands.items():
        facts: list[Checked] = [c for c in [s.budget, s.available, *s.unavailable, *s.options.values()] if c]
        lines.append(f"{r.members[p]}:" + ("" if facts else " abhi kuch nahi kaha"))
        for c in facts:
            k = c.claim
            what = rupees(k.amount) if k.amount else k.option or "dates"
            quote = text[k.message_id].replace("\n", " ")[:120]
            lines.append(f"  {k.kind} {what}: \"{quote}\"" + (" (kisi aur ne kaha)" if c.second_hand else ""))
    return "\n".join(lines)


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)  # its request log would show the token
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN is not set. Get one from @BotFather and put it in .env.")
    try:
        allowed = {int(c) for c in os.environ.get("TELEGRAM_GROUPS", "").replace(",", " ").split()}
        reader = os.environ.get("FAISLA_READER", "rules")
        if reader != "rules" and reader not in PROVIDERS:
            sys.exit("FAISLA_READER must be rules, gemini, claude or gpt.")
        extractor: Extractor = (RulesExtractor() if reader == "rules" else
                                PROVIDERS[reader](os.environ.get("FAISLA_KEY", ""), os.environ.get("FAISLA_MODEL", "")))
    except ValueError:
        sys.exit("TELEGRAM_GROUPS must be group IDs separated by commas.")
    except ExtractorError as e:
        sys.exit(str(e))
    bot = Bot(token, extractor, allowed, os.environ.get("FAISLA_ZONE", "Asia/Kolkata"))
    started, wait = False, 1
    while True:
        try:
            if not started:
                bot.start()
                started = True
                print(f"Running as @{bot.username} with the {extractor.name} reader. Ctrl+C to stop.")
            bot.poll()
            wait = 1
        except BadToken as e:
            sys.exit(str(e))
        except ConnectionError as e:
            print(f"{e} Trying again in {wait}s.")
            time.sleep(wait)
            wait = min(wait * 2, 60)
        except KeyboardInterrupt:
            return


if __name__ == "__main__":
    main()
