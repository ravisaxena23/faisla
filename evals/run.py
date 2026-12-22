"""Score an extractor on hand-labelled synthetic chats.

    python -m evals.run --extractor rules
    GEMINI_API_KEY=... python -m evals.run --extractor gemini
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from faisla.extract.base import Extractor
from faisla.extract.gemini import GeminiExtractor
from faisla.extract.rules import RulesExtractor
from faisla.models import Claim
from faisla.parser import parse
from faisla.pipeline import gather
from faisla.privacy import Aliases

CASES = Path(__file__).parent / "cases"


def _key(c: dict) -> tuple:
    return (c["kind"], c["person"], c["message_id"], c["amount"], (c["option"] or "").lower(), c["start"], c["end"])


def _named(c: Claim, al: Aliases) -> dict:
    return {**c.model_dump(mode="json"), "person": al.show(c.person)}


def score(extractor: Extractor, checked: bool = True) -> dict:
    right = said = wanted = 0
    rows = []
    for path in sorted(CASES.glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        messages, members, _ = parse(case["chat"])
        al = Aliases(members)
        hidden = al.hide_all(messages)
        claims = [g.claim for g in gather(hidden, extractor)[0]] if checked else extractor.extract(hidden)
        got = {_key(_named(c, al)) for c in claims}
        want = {_key(c) for c in case["expected"]}
        rows.append({"case": case["name"], "missed": sorted(map(str, want - got)), "wrong": sorted(map(str, got - want)),
                     "right": len(got & want), "of": len(want)})
        right, said, wanted = right + len(got & want), said + len(got), wanted + len(want)
    return {"precision": right / said if said else 1.0, "recall": right / wanted, "right": right, "said": said,
            "wanted": wanted, "rows": rows}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--extractor", choices=["rules", "gemini"], default="rules")
    p.add_argument("--details", action="store_true")
    a = p.parse_args()
    ex: Extractor = RulesExtractor() if a.extractor == "rules" else GeminiExtractor()
    s = score(ex)
    print(f"{'case':<20}{'right':>7}{'missed':>8}{'wrong':>7}")
    for r in s["rows"]:
        print(f"{r['case']:<20}{r['right']:>3}/{r['of']:<3}{len(r['missed']):>8}{len(r['wrong']):>7}")
        if a.details:
            for kind in ("missed", "wrong"):
                for c in r[kind]:
                    print(f"    {kind}: {c}")
    print(f"\n{a.extractor}: precision {s['precision']:.0%} ({s['right']}/{s['said']}), "
          f"recall {s['recall']:.0%} ({s['right']}/{s['wanted']})")


if __name__ == "__main__":
    main()
