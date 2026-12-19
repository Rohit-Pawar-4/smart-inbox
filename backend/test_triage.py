"""Tests for the LLM output handling and the API fallback path.

Run:  pytest -q   (from the backend folder)
No real database or API key is needed.
"""
import pytest

import triage
from triage import FALLBACK_CATEGORY, FALLBACK_URGENCY, parse_llm_output, triage_message

GOOD = (
    '{"category": "Billing", "urgency": "High", '
    '"summary": "Customer was charged twice.", '
    '"suggested_reply": "Sorry about that, we are checking your invoice."}'
)


def test_parses_valid_json():
    assert parse_llm_output(GOOD).category == "Billing"


def test_strips_markdown_fences():
    assert parse_llm_output(f"```json\n{GOOD}\n```").urgency == "High"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not json at all",
        '{"category": "Banana", "urgency": "High", "summary": "x", "suggested_reply": "y"}',
        '{"category": "Sales", "urgency": "Extreme", "summary": "x", "suggested_reply": "y"}',
        '{"category": "Sales"}',
    ],
)
def test_rejects_bad_output(raw):
    with pytest.raises(Exception):
        parse_llm_output(raw)


def _assert_fallback(result, error):
    assert result["category"] == FALLBACK_CATEGORY
    assert result["urgency"] == FALLBACK_URGENCY
    assert error


def test_malformed_json_falls_back(monkeypatch):
    monkeypatch.setattr(triage, "_call_gemini", lambda *a: "{broken json")
    _assert_fallback(*triage_message("A", "a@b.com", "hi"))


def test_timeout_falls_back(monkeypatch):
    def boom(*a):
        raise TimeoutError("timed out")

    monkeypatch.setattr(triage, "_call_gemini", boom)
    _assert_fallback(*triage_message("A", "a@b.com", "hi"))


def test_rate_limit_falls_back(monkeypatch):
    def boom(*a):
        raise RuntimeError("429 RESOURCE_EXHAUSTED")

    monkeypatch.setattr(triage, "_call_gemini", boom)
    _assert_fallback(*triage_message("A", "a@b.com", "hi"))


def test_success_path(monkeypatch):
    monkeypatch.setattr(triage, "_call_gemini", lambda *a: GOOD)
    result, error = triage_message("A", "a@b.com", "I was charged twice")
    assert error is None
    assert result["category"] == "Billing"


def test_api_saves_fallback_instead_of_crashing(monkeypatch):
    """End to end: LLM fails -> API still returns 201 with fallback values."""
    import app as app_module

    monkeypatch.setattr(triage, "_call_gemini", lambda *a: (_ for _ in ()).throw(TimeoutError("x")))
    saved = {}

    def fake_insert(name, contact, message, tri, error):
        saved.update(category=tri["category"], urgency=tri["urgency"], error=error)
        return {"id": 1, **saved}

    monkeypatch.setattr(app_module.db, "insert_inquiry", fake_insert)
    client = app_module.app.test_client()
    resp = client.post(
        "/api/inquiries",
        json={"name": "Asha", "contact": "asha@example.com", "message": "Help please"},
    )
    assert resp.status_code == 201
    assert saved["category"] == FALLBACK_CATEGORY
    assert saved["urgency"] == FALLBACK_URGENCY
    assert saved["error"]


def test_api_validation():
    import app as app_module

    client = app_module.app.test_client()
    assert client.post("/api/inquiries", json={}).status_code == 400
    bad = {"name": "A", "contact": "not-a-contact", "message": "hi"}
    assert client.post("/api/inquiries", json=bad).status_code == 400
