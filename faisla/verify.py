"""Check every claim against the message it cites. No model is involved."""
from __future__ import annotations

import re

from .models import Checked, Claim, Message, Rejected
from .privacy import _WORD

# Lengths are bounded so that a wall of digits is neither slow nor too big to convert.
_NUMBER = re.compile(r"(?<!\w)(?<!\d[.,])(\d{1,9}(?:,\d{2,3}){0,3}(?:\.\d{1,3})?)"
                     r" ?(k|hazaa?r|thousand|lakhs?|lacs?)?(?![a-z\d])", re.I)
_SCALE = {"k": 1000, "h": 1000, "t": 1000, "l": 100_000}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def amounts(text: str) -> set[int]:
    """Every amount written in text: 15k, 15,000, 1.5 lakh. In "12-15k" both are thousands."""
    out: set[int] = set()
    text = re.sub(r"(?<!\d)(\d{1,4}) ?(?:-|to|se) ?(\d{1,4}) ?k\b", r"\1k \2k", " ".join(text.split()), flags=re.I)
    for num, unit in _NUMBER.findall(text):
        value = float(num.replace(",", ""))
        out.add(round(value * (_SCALE[unit[0].lower()] if unit else 1)))
    return out


def _days(text: str) -> set[int]:
    return {int(d) for d in re.findall(r"(?<![\d,.])(\d{1,2})(?:st|nd|rd|th)?(?![\d,]|\.\d| ?k\b)", " ".join(text.split()), re.I)}


def _mentions(word: str, text: str) -> bool:
    """True when word appears as a whole word, so Goa is not found in "goals"."""
    return re.search(rf"(?<!{_WORD}){re.escape(word)}(?!{_WORD})", text, re.I) is not None


def check(claim: Claim, messages: dict[int, Message]) -> Checked | Rejected:
    def no(reason: str) -> Rejected:
        return Rejected(claim=claim, reason=reason)

    msg = messages.get(claim.message_id)
    if msg is None:
        return no("cites a message that does not exist")
    quote = _norm(claim.quote)
    if len(quote) < 2 or quote not in _norm(msg.text):
        return no("quote is not in the cited message")

    second_hand = claim.person != msg.sender
    if second_hand:
        if claim.person not in {m.sender for m in messages.values()}:
            return no("person is not in the chat")
        if not _mentions(claim.person, msg.text):
            return no("message was sent by someone else and does not name this person")

    if claim.kind in ("budget", "cost"):
        if claim.amount is None or claim.amount <= 0:
            return no("no amount given")
        if claim.amount not in amounts(claim.quote):
            return no("amount is not in the quote")
        if claim.kind == "budget" and claim.quote.rstrip().endswith("?"):
            return no("a question is not a budget")
    if claim.kind in ("want", "veto", "cost"):
        if not claim.option:
            return no("no option given")
        if not _mentions(claim.option, msg.text):
            return no("option is not named in the message")
    if claim.kind in ("available", "unavailable"):
        if not (claim.start or claim.end):
            return no("no dates given")
        if claim.start and claim.end and claim.start > claim.end:
            return no("dates are the wrong way round")
        if any(d and d.day not in _days(claim.quote) for d in (claim.start, claim.end)):
            return no("date is not in the quote")
        if any(d and not -1 <= (d - msg.ts.date()).days <= 366 for d in (claim.start, claim.end)):
            return no("date is not within a year after the message")
    return Checked(claim=claim, second_hand=second_hand)


def check_all(claims: list[Claim], messages: list[Message]) -> tuple[list[Checked], list[Rejected]]:
    by_id = {m.id: m for m in messages}
    good: list[Checked] = []
    bad: list[Rejected] = []
    seen: set[str] = set()
    for c in claims:
        key = c.model_dump_json(exclude={"quote"})
        if key in seen:
            continue
        seen.add(key)
        result = check(c, by_id)
        (good if isinstance(result, Checked) else bad).append(result)  # type: ignore[arg-type]
    return good, bad
