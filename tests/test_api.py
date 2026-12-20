import pytest
from fastapi.testclient import TestClient

from policy_assistant.api import create_app


@pytest.fixture
def client(index, monkeypatch):
    monkeypatch.setenv("ASSISTANT_MODE", "offline")
    return TestClient(create_app(index))


def test_config(client):
    cfg = client.get("/api/config").json()
    assert not cfg["ai_enabled"] and len(cfg["personas"]) == 3


def test_ask(client):
    r = client.post("/api/ask", json={"question": "What's the hotel limit in London?", "role": "employee"}).json()
    assert r["found"] and "$350" in r["text"] and r["citations"][0]["chunk_id"] == "expenses#daily-limits"


def test_policy_library_respects_roles(client):
    employee = {p["id"] for p in client.get("/api/policies", params={"role": "employee"}).json()}
    hr = {p["id"] for p in client.get("/api/policies", params={"role": "hr"}).json()}
    assert "separations" not in employee and "separations" in hr
    assert client.get("/api/policies/separations", params={"role": "employee"}).status_code == 404
    assert client.get("/api/policies/separations", params={"role": "hr"}).status_code == 200


def test_bad_input(client):
    assert client.post("/api/ask", json={"question": "hi", "role": "employee"}).status_code == 422
    assert client.post("/api/ask", json={"question": "hello there", "role": "ceo"}).status_code == 400


def test_eval_report(client):
    r = client.get("/api/evals").json()
    assert r["answers"]["offline"]["access_leaks"] == 0
