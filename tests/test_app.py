import pytest
from fastapi.testclient import TestClient

from faisla.app import app

web = TestClient(app, base_url="http://127.0.0.1")


def test_sample_chat_end_to_end():
    r = web.post("/api/decide", json={"chat": web.get("/static/sample.txt").text}).json()
    plan = r["plan"]
    names = r["members"]
    by_name = {names[p]: s for p, s in r["ledger"]["stands"].items()}
    assert by_name["Dev"]["budget"]["claim"]["amount"] == 13000  # changed from 18k
    assert by_name["Farhan"]["budget"]["second_hand"]
    assert plan["options"][0]["name"] == "Manali"
    assert plan["status"] == "blocked" and "Dev's limit is ₹13,000" in plan["problems"][0]
    assert (plan["window"]["start"], plan["window"]["end"]) == ("2026-12-26", "2026-12-30")
    assert "Farhan: budget (₹15,000 sahi hai?), dates, Manali ok hai?" in plan["message"]


def test_errors_are_plain_and_do_not_fall_back(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert web.post("/api/decide", json={"chat": "hello"}).status_code == 422
    r = web.post("/api/decide", json={"chat": "13/12/26, 21:41 - Asha: hi", "extractor": "gemini"})
    assert r.status_code == 502 and "GEMINI_API_KEY" in r.json()["detail"]


@pytest.mark.parametrize("nights", [0, 31])
def test_nights_are_bounded(nights):
    assert web.post("/api/decide", json={"chat": "x", "nights": nights}).status_code == 422
