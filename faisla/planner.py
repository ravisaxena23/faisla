"""Work out the best proposal. Same ledger in, same plan out."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel

from .ledger import Ledger, Stand

MAX_NIGHTS = 30


class Option(BaseModel):
    name: str
    cost: int | None
    wants: list[str]
    vetoes: list[str]
    over_budget: list[str]


class Window(BaseModel):
    start: date
    end: date
    can: list[str]
    cannot: list[str]


class Plan(BaseModel):
    status: Literal["ready", "waiting", "blocked"]
    options: list[Option]
    window: Window | None
    problems: list[str]
    notes: list[str]
    questions: dict[str, list[str]]
    message: str


def _free(s: Stand, d: date) -> bool:
    a = s.available
    if a and ((a.claim.start and d < a.claim.start) or (a.claim.end and d > a.claim.end)):
        return False
    return not any((u.claim.start is None or u.claim.start <= d) and (u.claim.end is None or d <= u.claim.end)
                   for u in s.unavailable)


def _best_window(stands: list[Stand], nights: int) -> Window | None:
    known = [s for s in stands if s.available or s.unavailable]
    edges = [d for s in known if s.available for d in (s.available.claim.start, s.available.claim.end) if d]
    if not edges:
        return None
    lo, hi = min(edges), max(edges)
    days = [lo + timedelta(n) for n in range((hi - lo).days + 1)]
    free = {s.person: [_free(s, d) for d in days] for s in known}
    best: tuple[tuple[int, int, int], Window] | None = None
    for i in range(len(days)):
        can = {s.person for s in known}
        for j in range(i, min(len(days), i + MAX_NIGHTS + 1)):
            can = {p for p in can if free[p][j]}
            if j - i < nights or not can:
                continue
            rank = (len(can), j - i, -i)  # most people, then longest, then earliest
            if best is None or rank > best[0]:
                best = (rank, Window(start=days[i], end=days[j], can=[s.person for s in known if s.person in can],
                                     cannot=[s.person for s in known if s.person not in can]))
    return best[1] if best else None


def _options(ledger: Ledger) -> list[Option]:
    names = set(ledger.costs) | {o for s in ledger.stands.values() for o in s.options}
    out = []
    for name in names:
        cost = ledger.costs[name].claim.amount if name in ledger.costs else None
        said = {p: s.options[name].claim.kind for p, s in ledger.stands.items()
                if name in s.options and s.confirmed(s.options[name])}
        out.append(Option(
            name=name, cost=cost,
            wants=[p for p, k in said.items() if k == "want"],
            vetoes=[p for p, k in said.items() if k == "veto"],
            over_budget=[p for p, s in ledger.stands.items()
                         if cost and s.budget and s.confirmed(s.budget) and (s.budget.claim.amount or 0) < cost],
        ))
    # Fewest people shut out first, then most support, then known and lower cost.
    return sorted(out, key=lambda o: (len(set(o.vetoes) | set(o.over_budget)), -len(o.wants),
                                      o.cost is None, o.cost or 0, o.name))


def rupees(n: int) -> str:
    s = str(n)
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    parts: list[str] = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join([*parts, tail])


def _span(w: Window) -> str:
    return f"{w.start.day} {w.start:%b} to {w.end.day} {w.end:%b}"


def make_plan(ledger: Ledger, nights: int = 3, people: int | None = None) -> Plan:
    """people is the real group size. Without it a plan is never ready, because an export
    only shows members who wrote something or were added while it was running."""
    stands = list(ledger.stands.values())
    options = _options(ledger)
    window = _best_window(stands, nights)
    top = options[0] if options else None
    problems: list[str] = []
    questions: dict[str, list[str]] = {}

    if top:
        if top.vetoes:
            problems.append(f"{', '.join(top.vetoes)} said no to {top.name}, "
                            "and no other option shuts out fewer people.")
        for p in top.over_budget:
            b = ledger.stands[p].budget.claim.amount  # type: ignore[union-attr]
            problems.append(f"{top.name} costs {rupees(top.cost or 0)} but {p}'s limit is {rupees(b or 0)}.")
    if window and window.cannot:
        problems.append(f"{', '.join(window.cannot)} cannot make {_span(window)}.")
    if not window and any(s.available for s in stands):
        problems.append(f"No {nights}-night stretch works for anyone within the dates given.")

    for s in stands:
        ask = []
        if s.budget is None:
            ask.append("budget")
        elif s.budget.second_hand:
            ask.append(f"budget ({rupees(s.budget.claim.amount or 0)} sahi hai?)")
        own_dates = [c for c in [s.available, *s.unavailable] if c]
        if not own_dates:
            ask.append("dates")
        elif all(c.second_hand for c in own_dates):
            ask.append("dates confirm")
        if top:
            view = s.options.get(top.name)
            if view is None or view.second_hand:
                ask.append(f"{top.name} ok hai?")
        if ask:
            questions[s.person] = ask

    notes: list[str] = []
    if people is None:
        notes.append(f"The export shows {len(stands)} people. Enter the real group size to check nobody is missing.")
    elif people > len(stands):
        notes.append(f"{people - len(stands)} of {people} people never appear in the export. Ask them directly.")
    elif people < len(stands):
        notes.append(f"The export shows {len(stands)} people, more than the {people} you entered.")

    status: Literal["ready", "waiting", "blocked"]
    if problems:
        status = "blocked"
    elif top is None or top.cost is None or window is None or questions or notes:
        status = "waiting"
    else:
        status = "ready"
    return Plan(status=status, options=options, window=window, problems=problems, notes=notes, questions=questions,
                message=_draft(top, window, problems, questions, status == "ready"))


def _draft(top: Option | None, window: Window | None, problems: list[str], questions: dict[str, list[str]],
           ready: bool) -> str:
    head = [top.name] if top else ["Jagah abhi tay nahi"]
    head.append(_span(window) if window else "dates abhi tay nahi")
    head.append(f"{rupees(top.cost)} per person" if top and top.cost else "kharcha pata karna hai")
    lines = ["Abhi tak ka plan: " + ", ".join(head) + "."]
    if problems:
        lines += ["", "Ye sort karna hai:"] + [f"- {p}" for p in problems]
    if questions:
        lines += ["", "Inka jawab chahiye:"] + [f"- {p}: {', '.join(q)}" for p, q in questions.items()]
    if ready:
        lines.append("Sab ok hai. Book karein?")
    return "\n".join(lines)
