"""Try the Telegram bot in a terminal. The real bot code runs against a pretend Telegram.

    python3 start.py chat
"""
from __future__ import annotations

import json
import time
from datetime import date, timedelta

import httpx

from . import telegram
from .extract.rules import RulesExtractor

GROUP = -1

def day(n: int, today: date | None = None) -> str:
    """The date n days from now, such as 5 jan. Fixed dates would stop working once they pass."""
    d = (today or date.today()) + timedelta(days=n)
    months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    return f"{d.day} {months[d.month - 1]}"


def example() -> str:
    return f"""Asha: Manali chalte hain, budget max 15k
Dev: Manali done, budget max 12k
Asha: {day(10)} se {day(15)} free hu
Dev: {day(11)} se {day(17)} leave hai
Asha: Manali 14,500 per person padega
Dev: /faisla
Farhan: Manali done, budget max 15k
Farhan: {day(10)} se {day(16)} free hu
Farhan: Manali 11,900 per person lagega, sasta hotel mila
Asha: /faisla"""


class PretendGroup:
    def __init__(self, people: int):
        self.people, self.updates, self.n = people, [], 0  # type: ignore[var-annotated]
        self.ids: dict[str, int] = {}
        self.bot = telegram.Bot("none", RulesExtractor(), {GROUP},
                                client=httpx.Client(transport=httpx.MockTransport(self._reply)))
        self.bot.start()

    def _reply(self, request: httpx.Request) -> httpx.Response:
        method, body = request.url.path.split("/")[-1], json.loads(request.content)
        if method == "sendMessage":
            print("\n    Faisla\n    " + body["text"].replace("\n", "\n    ") + "\n")
        result = {"getMe": {"id": 1, "username": "faisla", "can_read_all_group_messages": True},
                  "getChatMemberCount": self.people + 1, "getUpdates": self.updates}.get(method, {})
        return httpx.Response(200, json={"ok": True, "result": result})

    def say(self, name: str, text: str) -> None:
        self.n += 1
        user = self.ids.setdefault(name, len(self.ids) + 2)
        self.updates = [{"update_id": self.n, "message": {
            "message_id": self.n, "date": int(time.time()), "chat": {"id": GROUP, "type": "group"},
            "from": {"id": user, "first_name": name}, "text": text}}]
        self.bot.poll()


def main() -> None:
    telegram.WAIT_SECONDS = 0
    print("Pretend group chat. Nothing leaves this computer.\n"
          "Write as anyone:  Asha: budget max 15k\n"
          "Then ask:         /faisla   /why   /forget\n"
          "Or type:          example   quit\n")
    try:
        answer = input("How many people are in the group? [3] ").strip()
        group = PretendGroup(int(answer) if answer.isdigit() and int(answer) > 0 else 3)
        while True:
            line = input("> ").strip()
            if line == "quit":
                return
            if line == "example":
                for row in example().splitlines():
                    print(row)
                    group.say(*row.split(": ", 1))
            elif line.startswith("/"):
                group.say(next(iter(group.ids), "You"), line)
            elif ": " in line:
                name, text = line.split(": ", 1)
                group.say(name.strip(), text)
            elif line:
                print("Start with a name, like  Dev: Manali done")
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
