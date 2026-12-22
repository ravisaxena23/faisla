from datetime import date

from faisla.ledger import build
from faisla.models import Checked, Claim
from faisla.planner import make_plan, rupees


def c(kind, person, mid, second_hand=False, **kw):
    return Checked(claim=Claim(kind=kind, person=person, message_id=mid, quote="x", **kw), second_hand=second_hand)


D = lambda n: date(2026, 12, n)  # noqa: E731


def everyone_agrees():
    out = [c("cost", "P1", 1, option="Manali", amount=14000)]
    for i, p in enumerate(["P1", "P2"]):
        out += [c("budget", p, 2 + i, amount=15000), c("want", p, 2 + i, option="manali"),
                c("available", p, 2 + i, start=D(25), end=D(29 + i))]
    return out


def test_ready_only_when_everyone_has_answered():
    assert make_plan(build(["P1", "P2"], everyone_agrees()), people=2).status == "ready"
    plan = make_plan(build(["P1", "P2", "P3"], everyone_agrees()))
    assert plan.status == "waiting"
    assert plan.questions == {"P3": ["budget", "dates", "Manali ok hai?"]}


def test_latest_budget_wins_and_the_old_one_is_kept():
    led = build(["P1"], [c("budget", "P1", 9, amount=12000), c("budget", "P1", 3, amount=18000)])
    assert led.stands["P1"].budget.claim.amount == 12000
    assert led.stands["P1"].replaced[0].claim.amount == 18000


def test_second_hand_claim_never_beats_own_words_and_needs_confirming():
    own_first = [c("budget", "P1", 1, amount=10000), c("budget", "P1", 5, True, amount=20000)]
    assert build(["P1"], own_first).stands["P1"].budget.claim.amount == 10000
    plan = make_plan(build(["P1"], [c("budget", "P1", 1, True, amount=20000)]))
    assert "budget (₹20,000 sahi hai?)" in plan.questions["P1"]


def test_veto_and_over_budget_push_an_option_down():
    led = build(["P1", "P2"], [
        c("want", "P1", 1, option="Goa"), c("want", "P1", 2, option="Manali"), c("veto", "P2", 3, option="Goa"),
    ])
    assert [o.name for o in make_plan(led).options] == ["Manali", "Goa"]
    led = build(["P1"], [c("cost", "P1", 1, option="Goa", amount=20000), c("budget", "P1", 2, amount=15000)])
    plan = make_plan(led)
    assert plan.status == "blocked"
    assert "₹20,000" in plan.problems[0]


def test_dates_respect_blocked_days_and_report_who_cannot_come():
    led = build(["P1", "P2"], [
        c("available", "P1", 1, start=D(25), end=D(31)), c("unavailable", "P2", 2, start=D(29), end=D(29)),
    ])
    w = make_plan(led, nights=3).window
    assert (w.start, w.end, w.cannot) == (D(25), D(28), [])
    w = make_plan(led, nights=5).window
    assert w.cannot == ["P2"]


def test_a_later_yes_clears_a_blocked_day():
    led = build(["P1"], [c("unavailable", "P1", 1, start=D(28), end=D(28)),
                         c("available", "P1", 2, start=D(25), end=D(30))])
    assert led.stands["P1"].unavailable == []


def test_empty_chat_facts():
    plan = make_plan(build(["P1"], []))
    assert plan.status == "waiting" and plan.window is None


def test_rupees():
    assert [rupees(n) for n in (500, 14000, 150000, 12345678)] == ["₹500", "₹14,000", "₹1,50,000", "₹1,23,45,678"]
