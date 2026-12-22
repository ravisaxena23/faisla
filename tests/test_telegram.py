"""The bot against a fake Telegram. No live call is made."""
import json
from datetime import datetime, timezone

import httpx
import pytest

from faisla import telegram
from faisla.extract.rules import RulesExtractor
from faisla.telegram import BadToken, Bot

GROUP = -100123
START = int(datetime(2026, 12, 13, 12, tzinfo=timezone.utc).timestamp())


class Fake:
    def __init__(self, count=3, allowed=(GROUP,)):
        self.sent, self.count, self.updates, self.n = [], count, [], 0
        self.bot = Bot("SECRET", RulesExtractor(), set(allowed),
                       client=httpx.Client(transport=httpx.MockTransport(self.handle)))
        self.bot.start()

    def handle(self, request):
        method, body = request.url.path.split("/")[-1], json.loads(request.content)
        if method == "sendMessage":
            self.sent.append(body["text"])
        result = {"getMe": {"id": 99, "username": "FaislaBot", "can_read_all_group_messages": True},
                  "getChatMemberCount": self.count, "getUpdates": self.updates}.get(method, {})
        return httpx.Response(200, json={"ok": True, "result": result})

    def say(self, name, text, chat=GROUP, kind="supergroup", after=0, **extra):
        self.n += 1
        extra.setdefault("from", {"id": hash(name) % 10**6, "first_name": name})
        self.updates = [{"update_id": self.n, "message": {
            "message_id": self.n, "date": START + self.n * 60 + after, "chat": {"id": chat, "type": kind}, "text": text, **extra}}]
        self.bot.poll()
        return self.n


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(telegram, "WAIT_SECONDS", 0)


def agree(f, name):
    f.say(name, "budget max 15k")
    f.say(name, "25 se 29 free hu")
    f.say(name, "Manali done")


def test_group_chat_to_agreed_plan():
    f = Fake(count=3)  # two people and the bot
    agree(f, "Asha")
    f.say("Asha", "/faisla")
    assert "1 of 2 people never appear" in f.sent[-1] and "Book karein?" not in f.sent[-1]
    agree(f, "Dev")
    f.say("Dev", "Manali 12,800 per person padega")
    f.say("Dev", "/faisla@FaislaBot")
    assert "Manali, 25 Dec to 29 Dec, ₹12,800" in f.sent[-1] and "Book karein?" in f.sent[-1]
    f.say("Dev", "/why")
    assert 'Asha:\n  budget ₹15,000: "budget max 15k"' in f.sent[-1]


def test_it_speaks_only_when_asked():
    f = Fake()
    agree(f, "Asha")
    f.say("Asha", "/faisla@OtherBot")
    assert f.sent == []


def test_a_group_that_is_not_allowed_is_never_kept():
    f = Fake(allowed=())
    f.say("Asha", "budget max 15k")
    f.say("Asha", "/faisla")
    assert str(GROUP) in f.sent[-1]
    assert f.bot.groups == {}


def test_forget_edit_leave_and_age():
    f = Fake()
    n = f.say("Asha", "budget max 15k")
    f.bot.on_edit({"chat": {"id": GROUP}, "message_id": n, "text": "budget max 11k"})
    f.say("Asha", "/why")
    assert "₹11,000" in f.sent[-1]
    f.say("Dev", "budget max 9k")
    f.say("Dev", "", left_chat_member={"id": hash("Dev") % 10**6})
    f.say("Asha", "/why")
    assert "Dev" not in f.sent[-1]
    f.say("Asha", "hello", after=15 * 86400)
    assert [s.text for s in f.bot.groups[GROUP].said] == ["hello"]
    f.say("Asha", "/forget")
    assert not f.bot.groups[GROUP].said


def test_two_people_with_one_name_stay_apart():
    f = Fake()
    f.say("Asha", "budget max 15k", **{"from": {"id": 1, "first_name": "Asha"}})
    f.say("Asha", "budget max 9k", **{"from": {"id": 2, "first_name": "Asha"}})
    f.say("Asha", "/why", **{"from": {"id": 1, "first_name": "Asha"}})
    assert "Asha:\n  budget ₹15,000" in f.sent[-1] and "Asha (2):\n  budget ₹9,000" in f.sent[-1]


def test_errors_do_not_show_the_token():
    def fail(request):
        raise httpx.ConnectError(f"failed: {request.url}")
    bot = Bot("SECRET", RulesExtractor(), set(), client=httpx.Client(transport=httpx.MockTransport(fail)))
    with pytest.raises(ConnectionError) as e:
        bot.start()
    assert "SECRET" not in str(e.value) and e.value.__suppress_context__
    bot.client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(401, json={"ok": False})))
    with pytest.raises(BadToken):
        bot.start()
