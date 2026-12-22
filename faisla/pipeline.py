"""Chat text in, traceable proposal out."""
from __future__ import annotations

import time
from datetime import timedelta

from pydantic import BaseModel

from .extract.base import Extractor, ExtractorError
from .ledger import Ledger, build
from .models import Checked, Message, Rejected
from .parser import parse
from .planner import Plan, make_plan
from .privacy import Aliases
from .verify import check_all


class Step(BaseModel):
    name: str
    detail: str
    ms: int


class Result(BaseModel):
    members: dict[str, str]  # alias -> name, for display on this machine
    messages: list[Message]
    ledger: Ledger
    plan: Plan
    rejected: list[Rejected]
    warnings: list[str]
    steps: list[Step]


REPAIR_FAILED = "Repair failed"


def gather(messages: list[Message], extractor: Extractor) -> tuple[list[Checked], list[Rejected], list[Step]]:
    """Extract, verify, and give a model one chance to correct what failed."""
    steps: list[Step] = []
    t = time.perf_counter()

    def step(name: str, detail: str) -> None:
        nonlocal t
        now = time.perf_counter()
        steps.append(Step(name=name, detail=detail, ms=round((now - t) * 1000)))
        t = now

    claims = extractor.extract(messages)
    step("Extract", f"{len(claims)} claims from {len(messages)} messages using {extractor.name}")
    good, bad = check_all(claims, messages)
    step("Verify", f"{len(good)} accepted, {len(bad)} rejected")
    if bad and extractor.can_repair:
        try:
            fixed = extractor.extract(messages, bad)
        except ExtractorError as e:  # what was already checked is still good
            step(REPAIR_FAILED, str(e))
            return good, bad, steps
        known = {c.claim.model_dump_json(exclude={"quote"}) for c in good}
        more, still_bad = check_all([c for c in fixed if c.model_dump_json(exclude={"quote"}) not in known], messages)
        good += more
        corrected = {(c.claim.message_id, c.claim.kind) for c in more}
        bad = [r for r in bad if (r.claim.message_id, r.claim.kind) not in corrected] + still_bad
        step("Repair", f"{len(more)} more accepted after one retry")
    return good, bad, steps


def run(text: str, extractor: Extractor, nights: int = 3, days: int = 60, people: int | None = None) -> Result:
    messages, members, warnings = parse(text)
    return decide(messages, members, warnings, extractor, nights, days, people)


def decide(messages: list[Message], members: list[str], warnings: list[str], extractor: Extractor,
           nights: int = 3, days: int = 60, people: int | None = None) -> Result:
    """The same steps for any source of messages."""
    # A group's export can hold last year's trip too.
    cutoff = messages[-1].ts - timedelta(days=days)
    recent = [m for m in messages if m.ts >= cutoff]
    if len(recent) < len(messages):
        warnings.append(f"Older than {days} days and ignored: {len(messages) - len(recent)} messages.")
    messages = recent
    aliases = Aliases(members)
    hidden = aliases.hide_all(messages)
    good, bad, steps = gather(hidden, extractor)
    if any(s.name == REPAIR_FAILED for s in steps):
        warnings.append(f"A second look at {len(bad)} doubtful facts failed, so they were left out.")
    ledger = build(list(aliases.to_name), good)
    plan = make_plan(ledger, nights, people)
    plan.message = aliases.show(plan.message)
    plan.problems = [aliases.show(p) for p in plan.problems]
    return Result(members=aliases.to_name, messages=messages, ledger=ledger, plan=plan, rejected=bad,
                  warnings=warnings, steps=steps)
