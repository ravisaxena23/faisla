from __future__ import annotations

from typing import Protocol

from ..models import Claim, Message, Rejected


class ExtractorError(RuntimeError):
    """Shown to the user. Must not contain chat text or keys."""


class Extractor(Protocol):
    name: str
    can_repair: bool

    def extract(self, messages: list[Message], rejected: list[Rejected] | None = None) -> list[Claim]:
        """Return claims. When rejected is given, return corrected versions of those only."""
        ...
