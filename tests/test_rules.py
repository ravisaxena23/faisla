from datetime import date, datetime

import pytest

from faisla.extract.rules import RulesExtractor
from faisla.models import Message


@pytest.mark.parametrize("text,start,end", [
    ("25 se 29 free hu", date(2026, 12, 25), date(2026, 12, 29)),
    ("25-30 Dec free", date(2026, 12, 25), date(2026, 12, 30)),
    ("30 se 3 free hu", date(2026, 12, 30), date(2027, 1, 3)),
    ("27 ke baad free", date(2026, 12, 27), None),
])
def test_dates_work_with_and_without_a_month(text, start, end):
    m = Message(id=1, ts=datetime(2026, 12, 13), sender="P1", text=text)
    [c] = RulesExtractor().extract([m])
    assert (c.kind, c.start, c.end) == ("available", start, end)


def test_a_fact_about_someone_else_is_not_given_to_the_sender():
    m = Message(id=1, ts=datetime(2026, 12, 13), sender="P1", text="P2 ka budget 15k hai")
    [c] = RulesExtractor().extract([m])
    assert (c.person, c.amount) == ("P2", 15000)
