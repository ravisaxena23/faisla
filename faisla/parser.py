"""Read WhatsApp's "Export chat" text from Android and iPhone."""
from __future__ import annotations

import re
from datetime import datetime
from typing import NamedTuple

from .models import Message

# Android: 12/12/26, 9:41 pm - Asha: text     iPhone: [12/12/26, 9:41:03 PM] Asha: text
_LINE = re.compile(
    r"^\[?(\d{1,2})/(\d{1,2})/(\d{2,4}), ?(\d{1,2}):(\d{2})(?::\d{2})? ?([AaPp])?\.?(?: ?[Mm]\.?)?\]? ?(?:- )?(.*)$"
)
_MARK = "\u200e"  # iPhone puts this before text that WhatsApp wrote, not a person
_INVISIBLE = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_MEDIA = re.compile(r"<media omitted>|(image|video|sticker|audio|gif|document|contact card) omitted|"
                    r"(this message was|you) deleted( this message)?\.?|null", re.I)
_ADDED = re.compile(r"^.+? added (.+)$")
_JOINED = re.compile(r"^(.+?) joined\b")
_GONE = re.compile(r"^(?:.+? removed (.+)|(.+?) left)$")


class ParseError(ValueError):
    pass


class Chat(NamedTuple):
    messages: list[Message]
    members: list[str]  # everyone who wrote or was added and has not left
    warnings: list[str]


def _clean(line: str) -> str:
    return re.sub(r"[ \t\u00a0\u202f]+", " ", _INVISIBLE.sub("", line)).strip()


def _names(text: str) -> list[str]:
    return [n for n in re.split(r", | and ", text.rstrip(".")) if n.lower() not in ("you", "")]


def parse(text: str) -> Chat:
    """Return messages in order, who is in the group, and warnings the user should see."""
    rows: list[tuple[tuple[int, ...], str, bool]] = []
    for raw in text.splitlines():
        line = _clean(raw)
        m = _LINE.match(line)
        if m:
            a, b, y, hh, mm = (int(x) for x in m.groups()[:5])
            half = (m.group(6) or "").lower()
            if half:
                hh = hh % 12 + (12 if half == "p" else 0)
            # A mark at the start of the line is normal; one after "Name: " means WhatsApp wrote it.
            by_app = f": {_MARK}" in raw
            rows.append(((a, b, y + 2000 if y < 100 else y, hh, mm), m.group(7), by_app))
        elif rows and line:
            rows[-1] = (rows[-1][0], rows[-1][1] + "\n" + line, rows[-1][2])
    if not rows:
        raise ParseError("This does not look like a WhatsApp export. In the chat, use More > Export chat > Without media.")

    warnings: list[str] = []
    month_first = any(r[0][1] > 12 for r in rows)
    if month_first and any(r[0][0] > 12 for r in rows):
        raise ParseError("The dates mix day/month and month/day order.")
    if not month_first and not any(r[0][0] > 12 for r in rows):
        warnings.append("Dates could be day/month or month/day. Read as day/month.")

    messages: list[Message] = []
    members: dict[str, None] = {}  # ordered set
    skipped = 0
    for (a, b, y, hh, mm), body, by_app in rows:
        sender, sep, content = body.partition(": ")
        sender = sender.removeprefix("~").strip()
        content = content.replace("<This message was edited>", "").strip()
        if sep and _MEDIA.fullmatch(content):
            members[sender] = None
            skipped += 1
            continue
        if not sep or by_app or " changed " in sender:
            event = content if sep else body
            if g := _GONE.match(event):
                for n in _names(g[1] or g[2]):
                    members.pop(n.removeprefix("~").strip(), None)
            elif g := _ADDED.match(event) or _JOINED.match(event):
                members.update(dict.fromkeys(n.removeprefix("~").strip() for n in _names(g[1])))
            continue
        if not content:
            continue
        day, month = (b, a) if month_first else (a, b)
        try:
            if not 2009 <= y <= 2100:  # WhatsApp started in 2009
                raise ValueError
            ts = datetime(y, month, day, hh, mm)
        except ValueError as e:
            raise ParseError(f"Could not read the date {a}/{b}/{y}, {hh}:{mm:02d}.") from e
        members[sender] = None
        messages.append(Message(id=len(messages) + 1, ts=ts, sender=sender, text=content))
    if not messages:
        raise ParseError("The export has no text messages.")
    if not members:
        raise ParseError("Everyone in this export has left the group.")
    if skipped:
        warnings.append(f"Photos, voice notes and deleted messages skipped: {skipped}. Anything agreed there is missing.")
    return Chat(messages, list(members), warnings)
