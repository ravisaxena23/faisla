"""Shared types. A Claim is the only thing an extractor may return."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

Kind = Literal["budget", "available", "unavailable", "want", "veto", "cost"]


class Message(BaseModel):
    id: int
    ts: datetime
    sender: str
    text: str


class Claim(BaseModel):
    """One fact said in one message.

    budget       amount is the most this person will spend, per person
    available    person can travel from start to end; one side may be open
    unavailable  person cannot travel from start to end
    want / veto  person is for or against option
    cost         option is said to cost amount per person
    """

    kind: Kind
    person: str
    message_id: int
    quote: str
    amount: int | None = None
    option: str | None = None
    start: date | None = None
    end: date | None = None


class Rejected(BaseModel):
    claim: Claim
    reason: str


class Checked(BaseModel):
    claim: Claim
    second_hand: bool = False
