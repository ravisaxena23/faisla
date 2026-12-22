"""Keyword baseline. Works offline, and is the score the model has to beat."""
from __future__ import annotations

import re
from datetime import date, timedelta

from ..models import Claim, Kind, Message, Rejected
from ..verify import amounts

PLACES = ("manali", "goa", "shimla", "sangla", "jaipur", "udaipur", "jaisalmer", "rishikesh", "nepal", "pokhara",
          "kutch", "kasol", "mussoorie", "nainital", "gokarna", "leh", "kerala", "munnar")
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_MONTH = r"(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)"
_BUDGET = re.compile(r"budget|\bmax\b|zyada nahi|se upar nahi|afford", re.I)
_COST = re.compile(r"per head|per person|\bpp\b|padega|padegi|lagega|kharcha", re.I)
_VETO = re.compile(r"\b(nahi|nahin|mat|no|not|skip|never)\b", re.I)
_BUSY = re.compile(r"\b(nahi|nahin|not|busy|office|shaadi|exam)\b", re.I)
_FREE = re.compile(r"\b(free|available|leave|chhutti|chutti|aa sakt[aie]|can come)\b", re.I)
_ABOUT = re.compile(r"\b(P\d+) (?:ka|ki|ke|ko)\b")  # "P2 ka budget": the fact is about P2, not the sender
_RANGE = re.compile(rf"\b(\d{{1,2}}) ?{_MONTH}? ?(?:se|to|-|–) ?(\d{{1,2}})(?! ?k\b) ?{_MONTH}?", re.I)
_UNTIL = re.compile(rf"\b(\d{{1,2}}) ?{_MONTH}? ?(?:tak|ke pehle)\b", re.I)
_AFTER = re.compile(rf"\b(\d{{1,2}}) ?{_MONTH}? ?(?:ke baad|onwards)", re.I)
_ON = re.compile(rf"\b(\d{{1,2}}) ?{_MONTH}? ?ko\b", re.I)


def _date(day: str, month: str | None, sent: date) -> date | None:
    """The next such day on or after the message."""
    first = sent.replace(day=1)
    for _ in range(13):
        if month is None or first.month == _MONTHS[month[:3].lower()]:
            try:
                d = first.replace(day=int(day))
                if d >= sent:
                    return d
            except ValueError:
                pass
        first = (first + timedelta(32)).replace(day=1)
    return None


class RulesExtractor:
    name = "rules"
    can_repair = False

    def extract(self, messages: list[Message], rejected: list[Rejected] | None = None) -> list[Claim]:
        return [c for m in messages for c in self._one(m)]

    def _one(self, m: Message) -> list[Claim]:
        text, sent = m.text, m.ts.date()
        about = _ABOUT.search(text)

        def claim(kind: Kind, option: str | None = None, amount: int | None = None,
                  start: date | None = None, end: date | None = None) -> Claim:
            return Claim(kind=kind, person=about[1] if about else m.sender, message_id=m.id, quote=text,
                         option=option, amount=amount, start=start, end=end)

        places = [p for p in PLACES if re.search(rf"\b{p}\b", text, re.I)]
        big = [a for a in amounts(text) if a >= 1000]
        out: list[Claim] = []
        if big and places and _COST.search(text):
            return [claim("cost", option=places[0], amount=max(big))]
        if big and _BUDGET.search(text) and not text.rstrip().endswith("?"):
            out.append(claim("budget", amount=max(big)))
        if places and "?" not in text:
            view: Kind = "veto" if _VETO.search(text) else "want"
            out += [claim(view, option=p) for p in places]
        span = self._span(text, sent)
        if span:
            if _BUSY.search(text):
                out.append(claim("unavailable", start=span[0], end=span[1]))
            elif _FREE.search(text):
                out.append(claim("available", start=span[0], end=span[1]))
        return out

    @staticmethod
    def _span(text: str, sent: date) -> tuple[date | None, date | None] | None:
        if r := _RANGE.search(text):
            start = _date(r[1], r[2] or (r[4] if int(r[1]) <= int(r[3]) else None), sent)
            return (start, _date(r[3], r[4], start)) if start else None
        if r := _UNTIL.search(text):
            return None, _date(r[1], r[2], sent)
        if r := _AFTER.search(text):
            return _date(r[1], r[2], sent), None
        if r := _ON.search(text):
            d = _date(r[1], r[2], sent)
            return d, d
        return None
