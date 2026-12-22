"""Local web app. Chats are handled in memory and never written down."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .extract.base import Extractor, ExtractorError
from .extract.gemini import GeminiExtractor
from .extract.rules import RulesExtractor
from .parser import ParseError
from .pipeline import Result, run

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Faisla")


class Request(BaseModel):
    chat: str = Field(max_length=1_000_000)
    extractor: Literal["rules", "gemini"] = "rules"
    nights: int = Field(default=3, ge=1, le=30)


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/sample", include_in_schema=False)
def sample() -> FileResponse:
    return FileResponse(STATIC / "sample.txt", media_type="text/plain; charset=utf-8")


@app.get("/api/status")
def status() -> dict[str, bool]:
    return {"gemini": bool(os.environ.get("GEMINI_API_KEY"))}


@app.post("/api/decide")
def decide(req: Request) -> Result:
    try:
        extractor: Extractor = RulesExtractor() if req.extractor == "rules" else GeminiExtractor()
        return run(req.chat, extractor, req.nights)
    except ParseError as e:
        raise HTTPException(422, str(e)) from e
    except ExtractorError as e:
        raise HTTPException(502, str(e)) from e
