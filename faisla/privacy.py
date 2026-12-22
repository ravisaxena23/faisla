"""Replace names, phone numbers and emails before text leaves the machine."""
from __future__ import annotations

import re
from collections import Counter

from .models import Message

# Python's \w leaves out Hindi vowel signs, so the whole Devanagari block is added.
_WORD = r"[\w\u0900-\u097f]"
# Kept narrow on purpose: "10000-15000" is a budget and "25 26 27 28" is a list of dates.
_PHONE = re.compile(r"\+\d[\d -]{8,14}\d(?!\w)|(?<!\w)[6-9]\d{4} ?\d{5}(?!\w)")
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}\.[\w.]{1,63}")


class Aliases:
    def __init__(self, members: list[str]):
        self.to_alias = {name: f"P{i}" for i, name in enumerate(members, 1)}
        self.to_name = {v: k for k, v in self.to_alias.items()}
        parts = {name: self._parts(name) for name in members}
        shared = Counter(p for ps in parts.values() for p in ps)
        words: dict[str, str] = {}
        for name, alias in self.to_alias.items():
            # A name shared by two members cannot be mapped to either one.
            words.update({p: alias if shared[p] == 1 else "someone" for p in parts[name]})
        words.update({name.lower(): alias for name, alias in self.to_alias.items()})
        self._words = words
        keys = sorted((re.escape(w) for w in words), key=len, reverse=True)
        self._pattern = re.compile(rf"(?<!{_WORD})({'|'.join(keys)})(?!{_WORD})", re.I)

    @staticmethod
    def _parts(name: str) -> set[str]:
        """First name of two letters or more, and other names of four or more ("Das" also means ten)."""
        words = [w.lower() for w in name.split() if any(ch.isalpha() for ch in w)]
        return {w for i, w in enumerate(words) if len(w) >= (2 if i == 0 else 4)}

    def hide(self, text: str) -> str:
        text = self._pattern.sub(lambda m: self._words[m.group(1).lower()], text)
        return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))

    def hide_all(self, messages: list[Message]) -> list[Message]:
        # Someone who wrote and then left has no alias. Their facts no longer matter.
        return [m.model_copy(update={"sender": self.to_alias[m.sender], "text": self.hide(m.text)})
                for m in messages if m.sender in self.to_alias]

    def show(self, text: str) -> str:
        return re.sub(r"\bP\d+\b", lambda m: self.to_name.get(m.group(0), m.group(0)), text)
