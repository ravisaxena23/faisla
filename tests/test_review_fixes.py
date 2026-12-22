"""One test per problem confirmed in docs/REVIEW.md. Each failed before its fix."""
import time
from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from faisla.app import app
from faisla.extract.base import ExtractorError
from faisla.extract.gemini import MAX_MESSAGES, GeminiExtractor
from faisla.extract.rules import RulesExtractor
from faisla.models import Claim, Message, Rejected
from faisla.parser import ParseError, parse
from faisla.pipeline import run
from faisla.privacy import Aliases
from faisla.verify import check

LINE = "13/12/26, 21:41 - Asha: "
RULES = RulesExtractor()
AGREED = LINE + "budget max 15k\n" + LINE + "Manali done\n" + LINE + "25 se 29 free\n" + LINE + "Manali 9k per head"


# R1: silence counted as agreement
def test_r1_a_member_who_never_wrote_blocks_ready():
    r = run("13/12/26, 21:40 - Asha added Dev\n" + AGREED, RULES, people=2)
    assert r.plan.status == "waiting"
    assert "Dev: budget, dates, Manali ok hai?" in r.plan.message


def test_r1_ready_needs_the_real_group_size():
    assert run(AGREED, RULES).plan.status == "waiting"
    assert run(AGREED, RULES, people=3).plan.status == "waiting"
    assert run(AGREED, RULES, people=1).plan.status == "ready"


def test_r1_people_who_left_are_not_waited_for():
    text = "13/12/26, 21:40 - Asha added Dev and Kabir\n13/12/26, 21:40 - Dev left\n13/12/26, 21:40 - Asha removed Kabir\n"
    assert parse(text + AGREED).members == ["Asha"]


def test_r1_a_group_everyone_left_is_a_clear_error():
    with pytest.raises(ParseError, match="left"):
        parse(LINE + "hi\n13/12/26, 21:45 - Asha left")


# R2: facts from an old trip
def test_r2_old_messages_are_ignored_and_reported():
    r = run("13/12/24, 21:41 - Dev: budget max 9k\n" + AGREED, RULES, days=60)
    dev = next(s for p, s in r.ledger.stands.items() if r.members[p] == "Dev")
    assert dev.budget is None
    assert any("Older than 60 days" in w for w in r.warnings)


# R3: names reaching the model
@pytest.mark.parametrize("name,text", [
    ("~ Asha Rao", "asha ka 12k"), ("Asha Kapoor", "kapoor ka 12k"), ("आशा राव", "आशा का 12k"),
    ("Asha Rao", "@\u2068Asha Rao\u2069 ka 12k"),
])
def test_r3_every_part_of_a_name_is_hidden(name, text):
    chat = parse(f"13/12/26, 21:41 - {name}: hi\n13/12/26, 21:42 - Zed: {text}")
    hidden = Aliases(chat.members).hide(chat.messages[1].text)
    assert "P1" in hidden and not any(w.lower() in hidden.lower() for w in name.replace("~", "").split())


# R4: iPhone system lines read as people and messages
def test_r4_iphone_system_lines_are_not_messages():
    chat = parse("[13/12/26, 9:41:03 PM] Trip Gang: \u200eMessages and calls are end-to-end encrypted.\n"
                 "[13/12/26, 9:42:03 PM] Asha: \u200eAsha added Dev\n"
                 "[13/12/26, 9:43:03 PM] Asha: \u200eimage omitted\n[13/12/26, 9:43:03 PM] Asha: hi")
    assert [m.text for m in chat.messages] == ["hi"]
    assert sorted(chat.members) == ["Asha", "Dev"]


# R5: crashes
@pytest.mark.parametrize("text", [LINE + "budget " + "9" * 400, LINE + "budget 1" + ",999" * 200])
def test_r5_absurd_numbers_do_not_crash(text):
    run(text, RULES)


def test_r5_absurd_years_are_a_clear_error():
    with pytest.raises(ParseError):
        parse("31/12/9999, 21:41 - Asha: 30 se 31 free")


def test_r5_gemini_sending_html_is_a_clear_error():
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text="<html>")))
    with pytest.raises(ExtractorError):
        run(LINE + "hi", GeminiExtractor("k", client=client, wait=0))


# R6: one long message could hang the app for minutes
@pytest.mark.parametrize("body", ["a" * 200_000, "1" + " " * 200_000 + "x", "1" * 200_000, "1 " * 100_000])
def test_r6_long_messages_stay_fast(body):
    t = time.perf_counter()
    run(LINE + body, RULES)
    assert time.perf_counter() - t < 3


# R7: place matched inside another word
def test_r7_goa_is_not_in_goals():
    m = {1: Message(id=1, ts=datetime(2026, 12, 13), sender="P1", text="trip goals set karo")}
    assert isinstance(check(Claim(kind="want", person="P1", message_id=1, quote="goals", option="Goa"), m), Rejected)


# R8: other websites reaching the local app
def test_r8_only_local_hosts_and_a_strict_page_policy():
    web = TestClient(app, base_url="http://127.0.0.1")
    assert web.get("/api/status", headers={"Host": "evil.example"}).status_code == 400
    h = web.get("/").headers
    assert "script-src 'self'" in h["content-security-policy"] and "unsafe-inline" not in h["content-security-policy"]
    assert web.get("/api/status").headers["cache-control"] == "no-store"


# R9: a huge chat could mean hundreds of paid calls
def test_r9_gemini_refuses_more_messages_than_the_limit():
    calls = []
    client = httpx.Client(transport=httpx.MockTransport(lambda r: calls.append(r) or httpx.Response(500)))
    with pytest.raises(ExtractorError, match="fewer days"):
        run("\n".join([LINE + "hi"] * (MAX_MESSAGES + 1)), GeminiExtractor("k", client=client, wait=0))
    assert calls == []
