"""The verifier must catch a lying extractor."""
from datetime import date, datetime

import pytest

from faisla.models import Checked, Claim, Message
from faisla.verify import amounts, check

MSGS = {
    1: Message(id=1, ts=datetime(2026, 12, 13), sender="P1", text="mera budget max 15k hai, 25 se 29 free"),
    2: Message(id=2, ts=datetime(2026, 12, 13), sender="P2", text="Manali 14,000 per head padega. P1 ka 20k chalega"),
    3: Message(id=3, ts=datetime(2026, 12, 13), sender="P3", text="20k chalega?"),
}


def claim(**kw):
    return Claim(**{"kind": "budget", "person": "P1", "message_id": 1, "quote": "budget max 15k", "amount": 15000, **kw})


def test_true_claims_pass():
    assert isinstance(check(claim(), MSGS), Checked)
    assert isinstance(check(claim(kind="available", quote="25 se 29 free", amount=None,
                                  start=date(2026, 12, 25), end=date(2026, 12, 29)), MSGS), Checked)
    assert isinstance(check(claim(kind="cost", person="P2", message_id=2, quote="Manali 14,000 per head",
                                  amount=14000, option="Manali"), MSGS), Checked)


@pytest.mark.parametrize("lie,reason", [
    (dict(message_id=99), "does not exist"),
    (dict(quote="budget max 50k", amount=50000), "quote is not"),
    (dict(quote=" "), "quote is not"),
    (dict(amount=1500), "amount is not"),
    (dict(amount=None), "no amount"),
    (dict(person="P3"), "does not name"),
    (dict(person="P9"), "not in the chat"),
    (dict(kind="want", option="Goa"), "option is not named"),
    (dict(kind="available", quote="25 se 29 free", start=date(2026, 12, 25), end=date(2026, 12, 30)), "date is not in"),
    (dict(kind="available", quote="25 se 29 free", start=date(2028, 12, 25)), "within a year"),
    (dict(person="P3", message_id=3, quote="20k chalega?", amount=20000), "question"),
])
def test_lies_are_rejected(lie, reason):
    assert reason in check(claim(**lie), MSGS).reason


def test_speaking_for_someone_else_is_marked():
    r = check(claim(message_id=2, quote="P1 ka 20k chalega", amount=20000), MSGS)
    assert r.second_hand


@pytest.mark.parametrize("text,want", [
    ("15k", {15000}), ("15,000", {15000}), ("1.5 lakh", {150000}), ("12-15k", {12000, 15000}),
    ("15 hazaar", {15000}), ("15 hazar", {15000}), ("P1 15000/-", {15000}), ("1,50,000", {150000}), ("5km", set()), ("Rs.15000", {15000}),
])
def test_amounts(text, want):
    assert want == amounts(text)
