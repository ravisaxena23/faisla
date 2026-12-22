"""Local web app. Chats and keys are used for one request and never written down or logged."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi import Request as WebRequest
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, SecretStr
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import VERSION
from .extract.base import Extractor, ExtractorError
from .extract.llm import PROVIDERS
from .extract.rules import RulesExtractor
from .parser import ParseError
from .pipeline import Result, run

STATIC = Path(__file__).parent / "static"
# The built-in API docs load scripts from another site, which the page policy forbids.
app = FastAPI(title="Faisla", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
# Stops another website from reaching this local app through DNS rebinding.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                               "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


@app.middleware("http")
async def add_headers(request: WebRequest, call_next) -> Response:
    response = await call_next(request)
    response.headers.update(HEADERS)
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request: WebRequest, exc: RequestValidationError) -> JSONResponse:
    # The standard reply repeats what was sent, which can include the key and the chat.
    return JSONResponse({"detail": "Check the numbers you entered and the size of the chat."}, 422)


Provider = Literal["gemini", "claude", "gpt"]


class KeyCheck(BaseModel):
    provider: Provider
    key: SecretStr = Field(max_length=400)


class Request(BaseModel):
    chat: str = Field(max_length=1_000_000)
    reader: Literal["rules", "gemini", "claude", "gpt"] = "rules"
    key: SecretStr = Field(default=SecretStr(""), max_length=400)
    model: str = Field(default="", max_length=100)
    nights: int = Field(default=3, ge=1, le=30)
    days: int = Field(default=60, ge=1, le=3650)
    people: int | None = Field(default=None, ge=1, le=1024)


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/status")
def status() -> dict[str, str]:
    """The page compares this with its own version to notice an old copy still running."""
    return {"version": VERSION}


@app.post("/api/models")
def models(req: KeyCheck) -> dict[str, list[str]]:
    """Check a key by listing the models it can use."""
    try:
        return {"models": PROVIDERS[req.provider](req.key.get_secret_value()).models()}
    except ExtractorError as e:
        raise HTTPException(502, str(e)) from None


@app.post("/api/decide")
def decide(req: Request) -> Result:
    try:
        extractor: Extractor = (RulesExtractor() if req.reader == "rules"
                                else PROVIDERS[req.reader](req.key.get_secret_value(), req.model))
        return run(req.chat, extractor, req.nights, req.days, req.people)
    except ParseError as e:
        raise HTTPException(422, str(e)) from e
    except ExtractorError as e:
        raise HTTPException(502, str(e)) from None
