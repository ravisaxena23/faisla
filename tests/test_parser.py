import pytest

from faisla.parser import ParseError, parse
from faisla.privacy import Aliases


def test_android_and_iphone_formats_agree():
    a, *_ = parse("13/12/26, 9:41 pm - Asha: Manali?\n13/12/26, 9:42 pm - Dev: haan")
    i, *_ = parse("[13/12/26, 9:41:03\u202fPM] Asha: Manali?\n\u200e[13/12/26, 9:42:10\u202fPM] Dev: haan")
    assert a == i
    assert a[0].ts.hour == 21


def test_multiline_system_and_media_lines():
    msgs, _, warnings = parse(
        "13/12/26, 21:41 - Messages are end-to-end encrypted.\n"
        "13/12/26, 21:42 - Asha: line one\nline two: with colon\n"
        "13/12/26, 21:43 - Dev: <Media omitted>"
    )
    assert [m.text for m in msgs] == ["line one\nline two: with colon"]
    assert "skipped: 1" in warnings[0]


def test_month_first_is_detected_and_ambiguity_is_reported():
    msgs, members, _ = parse("12/13/26, 9:41 PM - Asha: hi")
    assert (msgs[0].ts.day, msgs[0].ts.month) == (13, 12)
    warnings = parse("05/12/26, 21:41 - Asha: hi")
    assert "day/month" in warnings.warnings[0]


@pytest.mark.parametrize("bad", ["", "hello", "13/12/26, 21:41 - Asha added Dev"])
def test_unusable_input_is_an_error(bad):
    with pytest.raises(ParseError):
        parse(bad)


def test_names_phones_and_emails_are_hidden():
    msgs, members, _ = parse(
        "13/12/26, 21:41 - Asha Rao: Dev ka number +91 98765 43210, dev@example.com\n"
        "13/12/26, 21:42 - Dev: ok asha"
    )
    al = Aliases(members)
    hidden = al.hide_all(msgs)
    assert hidden[0].text == "P2 ka number [phone], [email]"
    assert hidden[1].text == "ok P1"
    assert al.show("P1 and P2") == "Asha Rao and Dev"


def test_shared_first_name_is_not_guessed():
    msgs, members, _ = parse("13/12/26, 21:41 - Asha Rao: hi\n13/12/26, 21:42 - Asha Jain: hi\n13/12/26, 21:43 - Dev: asha ka 12k")
    assert Aliases(members).hide(msgs[2].text) == "someone ka 12k"


@pytest.mark.parametrize("text", ["10000-15000 per person", "25 26 27 28 29 free hu"])
def test_budgets_and_dates_are_not_mistaken_for_phone_numbers(text):
    msgs, members, _ = parse(f"13/12/26, 21:41 - Asha: {text}")
    assert Aliases(members).hide(text) == text
