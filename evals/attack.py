"""Corrupt every correct claim in known ways and count how many the verifier stops.

    python -m evals.attack
"""
from __future__ import annotations

import json
from collections import Counter

from evals.run import CASES
from faisla.models import Checked, Claim
from faisla.parser import parse
from faisla.verify import check


def attacks(c: Claim, senders: list[str], last_id: int):
    yield "made-up quote", c.model_copy(update={"quote": c.quote + " pakka"})
    yield "message that does not exist", c.model_copy(update={"message_id": last_id + 1})
    if c.amount:
        yield "amount off by 1,000", c.model_copy(update={"amount": c.amount + 1000})
        yield "amount missing a zero", c.model_copy(update={"amount": c.amount // 10})
    if c.option:
        yield "different place", c.model_copy(update={"option": "Darjeeling"})
    for side in ("start", "end"):
        d = getattr(c, side)
        if d:
            yield "date off by two days", c.model_copy(update={side: d.replace(day=(d.day + 1) % 28 + 1)})
            break
    if c.kind != "cost":  # who quoted a price does not matter
        for other in senders:
            if other != c.person:
                yield "given to another person", c.model_copy(update={"person": other})
                break
    flip = {"want": "veto", "veto": "want", "available": "unavailable", "unavailable": "available"}
    if c.kind in flip:
        yield "yes turned into no", c.model_copy(update={"kind": flip[c.kind]})


def main() -> None:
    total: Counter[str] = Counter()
    stopped: Counter[str] = Counter()
    kept = true = 0
    for path in sorted(CASES.glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        messages, _ = parse(case["chat"])
        by_id = {m.id: m for m in messages}
        senders = list(dict.fromkeys(m.sender for m in messages))
        for e in case["expected"]:
            good = Claim(**e, quote=by_id[e["message_id"]].text)
            true += 1
            kept += isinstance(check(good, by_id), Checked)
            for name, bad in attacks(good, senders, len(messages)):
                total[name] += 1
                stopped[name] += not isinstance(check(bad, by_id), Checked)
    print(f"correct claims kept: {kept}/{true}\n")
    for name in total:
        print(f"{name:<30}{stopped[name]:>3}/{total[name]} stopped")


if __name__ == "__main__":
    main()
