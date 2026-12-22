"""What each person has said so far. The latest word wins and the old one is kept."""
from __future__ import annotations

from pydantic import BaseModel

from .models import Checked


class Stand(BaseModel):
    person: str
    budget: Checked | None = None
    available: Checked | None = None
    unavailable: list[Checked] = []
    options: dict[str, Checked] = {}  # option -> latest want or veto
    replaced: list[Checked] = []

    def confirmed(self, c: Checked | None) -> bool:
        return c is not None and not c.second_hand


class Ledger(BaseModel):
    stands: dict[str, Stand]
    costs: dict[str, Checked]


def _beats(new: Checked, old: Checked | None) -> bool:
    """A person's own words beat anything said on their behalf, whatever the order."""
    return old is None or old.second_hand or not new.second_hand


def build(members: list[str], checked: list[Checked]) -> Ledger:
    stands = {p: Stand(person=p) for p in members}
    costs: dict[str, Checked] = {}
    # Dates are ordered so that "28 se free" and "30 ko nahi" in one message both survive.
    for c in sorted(checked, key=lambda c: (c.claim.message_id, c.claim.kind)):
        claim, s = c.claim, stands[c.claim.person]
        opt = (claim.option or "").strip().title()
        if claim.kind == "cost":
            costs[opt] = c
        elif claim.kind in ("budget", "available"):
            old = getattr(s, claim.kind)
            if not _beats(c, old):
                s.replaced.append(c)
                continue
            if old:
                s.replaced.append(old)
            setattr(s, claim.kind, c)
            if claim.kind == "available":
                gone = [u for u in s.unavailable if _covers(c, u) and _beats(c, u)]
                s.replaced += gone
                s.unavailable = [u for u in s.unavailable if u not in gone]
        elif claim.kind == "unavailable":
            s.unavailable.append(c)
        else:
            old = s.options.get(opt)
            if not _beats(c, old):
                s.replaced.append(c)
                continue
            if old and old.claim.kind != claim.kind:
                s.replaced.append(old)
            s.options[opt] = c
    return Ledger(stands=stands, costs=costs)


def _covers(a: Checked, b: Checked) -> bool:
    """True when the free dates in a include all the blocked dates in b."""
    if a.claim.message_id == b.claim.message_id:
        return False
    x, y = a.claim, b.claim
    left = x.start is None or (y.start is not None and x.start <= y.start)
    right = x.end is None or (y.end is not None and x.end >= y.end)
    return left and right
