"""Replace names, phone numbers and emails before text leaves the machine."""
from __future__ import annotations

import re

from .models import Message

# Kept narrow on purpose: "10000-15000" is a budget and "25 26 27 28" is a list of dates.
_PHONE = re.compile(r"\+\d[\d\s-]{8,14}\d(?!\w)|(?<!\w)[6-9]\d{4} ?\d{5}(?!\w)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


class Aliases:
    def __init__(self, messages: list[Message]):
        members = list(dict.fromkeys(m.sender for m in messages))
        self.to_alias = {name: f"P{i}" for i, name in enumerate(members, 1)}
        self.to_name = {v: k for k, v in self.to_alias.items()}
        firsts = [n.split()[0].lower() for n in members]
        words: dict[str, str] = {}
        for name, alias in self.to_alias.items():
            words[name.lower()] = alias
            first = name.split()[0]
            # A first name shared by two members cannot be mapped to either one.
            if len(first) > 1 and first.isalpha():
                words[first.lower()] = alias if firsts.count(first.lower()) == 1 else "someone"
        self._words = words
        keys = sorted((re.escape(w) for w in words), key=len, reverse=True)
        self._pattern = re.compile(r"(?<!\w)(" + "|".join(keys) + r")(?!\w)", re.I)

    def hide(self, text: str) -> str:
        text = self._pattern.sub(lambda m: self._words[m.group(1).lower()], text)
        return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))

    def hide_all(self, messages: list[Message]) -> list[Message]:
        return [m.model_copy(update={"sender": self.to_alias[m.sender], "text": self.hide(m.text)}) for m in messages]

    def show(self, text: str) -> str:
        return re.sub(r"\bP\d+\b", lambda m: self.to_name.get(m.group(0), m.group(0)), text)
