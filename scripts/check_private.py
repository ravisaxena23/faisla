"""Fail if a file git would publish holds a key, a phone number or a chat export."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYS = re.compile(r"\b\d{8,10}:[\w-]{35}\b|AIza[\w-]{30,}|AQ\.[\w-]{30,}|github_pat_\w{20,}|gh[pousr]_\w{30,}|sk-[\w-]{20,}|"
                  r"-----BEGIN [A-Z ]*PRIVATE KEY")
PHONE = re.compile(r"(?<![\w.])(?:\+91[ -]?)?[6-9]\d{4} ?\d{5}(?!\w)")
EXPORT = re.compile(r"^\[?\d{1,2}/\d{1,2}/\d{2,4}, \d{1,2}:\d{2}.*?: ", re.M)
# Invented chats live here. "98765 43210" is the usual made-up number.
INVENTED = ("evals/cases/", "tests/", "docs/", "faisla/static/sample.txt")
MADE_UP = "9876543210"


def problems(name: str, text: str) -> list[str]:
    found = []
    if KEYS.search(text):
        found.append("looks like it holds a key")
    if any(re.sub(r"\D", "", p)[-10:] != MADE_UP for p in PHONE.findall(text)):
        found.append("holds a phone number")
    if len(EXPORT.findall(text)) > 3 and not name.startswith(INVENTED):
        found.append("looks like a chat export")
    return found


def main() -> int:
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True,
                           text=True, check=True).stdout.split("\0")
    bad = 0
    for name in filter(None, names):
        path = ROOT / name
        if not path.is_file():
            continue
        for p in problems(name, path.read_text(encoding="utf-8", errors="ignore")):
            print(f"{name}: {p}")  # never print the match itself
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
