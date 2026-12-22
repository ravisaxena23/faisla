"""Score an extractor on hand-labelled synthetic chats.

    python -m evals.run --extractor rules
    python -m evals.run --extractor gemini     (or claude, gpt; asks for the key and does not save it)
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

from faisla.extract.base import Extractor, ExtractorError
from faisla.extract.llm import PROVIDERS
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


def score(extractor: Extractor, checked: bool = True, progress: bool = False) -> dict:
    right = said = wanted = 0
    rows = []
    for path in sorted(CASES.glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        if progress:
            print(f"Reading {case['name']}", file=sys.stderr)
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
    p.add_argument("--extractor", choices=["rules", *PROVIDERS], default="rules")
    p.add_argument("--model", default="", help="leave out for the suggested model")
    p.add_argument("--details", action="store_true")
    p.add_argument("--save", help="also write the result to this file")
    a = p.parse_args()
    try:
        # A free key allows few calls a minute, so wait longer between tries.
        ex: Extractor
        if a.extractor == "rules":
            ex = RulesExtractor()
        else:
            key = getpass.getpass(f"Paste your {PROVIDERS[a.extractor].name} key. It is not shown or saved: ")
            ex = PROVIDERS[a.extractor](key, a.model, wait=20, patience=240, total=3600)
            if not a.model:
                ex.model = ex.models()[0]
            print(f"Using {ex.model}", file=sys.stderr)
        s = score(ex, progress=a.extractor != "rules")
    except ExtractorError as e:
        sys.exit(str(e))
    out = [f"{'case':<20}{'right':>7}{'missed':>8}{'wrong':>7}"]
    for r in s["rows"]:
        out.append(f"{r['case']:<20}{r['right']:>3}/{r['of']:<3}{len(r['missed']):>8}{len(r['wrong']):>7}")
        if a.details:
            out += [f"    {kind}: {c}" for kind in ("missed", "wrong") for c in r[kind]]
    name = getattr(ex, "model", ex.name)
    out.append(f"\n{name}: precision {s['precision']:.0%} ({s['right']}/{s['said']}), "
               f"recall {s['recall']:.0%} ({s['right']}/{s['wanted']})")
    print("\n".join(out))
    if a.save:
        Path(a.save).write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"\nSaved in {a.save}")


if __name__ == "__main__":
    main()
