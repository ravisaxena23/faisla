"""Read WhatsApp's "Export chat" text from Android and iPhone."""
from __future__ import annotations

import re
from datetime import datetime

from .models import Message

# Android: 12/12/26, 9:41 pm - Asha: text     iPhone: [12/12/26, 9:41:03 PM] Asha: text
_LINE = re.compile(
    r"^\[?(\d{1,2})/(\d{1,2})/(\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp])?\.?\s*(?:[Mm]\.?)?\]?\s*(?:-\s*)?(.*)$"
)
_INVISIBLE = re.compile("[\u200e\u200f\u202a-\u202e\ufeff]")
_SKIP = ("<media omitted>", "image omitted", "video omitted", "sticker omitted", "audio omitted",
         "this message was deleted", "you deleted this message", "null")


class ParseError(ValueError):
    pass


def parse(text: str) -> tuple[list[Message], list[str]]:
    """Return messages in order, plus warnings the user should see."""
    text = _INVISIBLE.sub("", text).replace("\u202f", " ").replace("\u00a0", " ")
    rows: list[tuple[tuple[int, ...], str]] = []
    for line in text.splitlines():
        m = _LINE.match(line)
        if m:
            a, b, y, hh, mm = (int(x) for x in m.groups()[:5])
            half = (m.group(6) or "").lower()
            if half:
                hh = hh % 12 + (12 if half == "p" else 0)
            rows.append(((a, b, y + 2000 if y < 100 else y, hh, mm), m.group(7)))
        elif rows and line.strip():
            rows[-1] = (rows[-1][0], rows[-1][1] + "\n" + line.strip())
    if not rows:
        raise ParseError("This does not look like a WhatsApp export. In the chat, use More > Export chat > Without media.")

    warnings: list[str] = []
    month_first = any(r[0][1] > 12 for r in rows)
    if month_first and any(r[0][0] > 12 for r in rows):
        raise ParseError("The dates mix day/month and month/day order.")
    if not month_first and not any(r[0][0] > 12 for r in rows):
        warnings.append("Dates could be day/month or month/day. Read as day/month.")

    messages: list[Message] = []
    skipped = 0
    for (a, b, y, hh, mm), body in rows:
        sender, sep, content = body.partition(": ")
        if not sep:  # "Asha added Dev", encryption notice
            continue
        content = content.replace("<This message was edited>", "").strip()
        if not content or content.lower() in _SKIP:
            skipped += 1
            continue
        day, month = (b, a) if month_first else (a, b)
        try:
            ts = datetime(y, month, day, hh, mm)
        except ValueError as e:
            raise ParseError(f"Could not read the date {a}/{b}/{y}.") from e
        messages.append(Message(id=len(messages) + 1, ts=ts, sender=sender.strip(), text=content))
    if not messages:
        raise ParseError("The export has no text messages.")
    if skipped:
        warnings.append(f"Photos, voice notes and deleted messages skipped: {skipped}. Anything agreed there is missing.")
    return messages, warnings
