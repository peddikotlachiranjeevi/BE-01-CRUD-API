import os

os.environ["LLM_ENABLED"] = "true"
os.environ["LLM_STUB"] = "1"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_billing_triage():
    response = client.post("/triage", json={"text": "I was charged twice for my subscription and need a refund urgently."})
    assert response.status_code == 200
    assert response.json()["category"] == "billing"
    assert response.json()["urgency"] == "high"


def test_billing_invoice():
    response = client.post("/triage", json={"text": "Please send me the invoice for my latest payment."})
    assert response.status_code == 200
    assert response.json()["category"] == "billing"


def test_bug_triage():
    response = client.post("/triage", json={"text": "The application crashes every time I open the dashboard."})
    assert response.status_code == 200
    assert response.json()["category"] == "bug"


def test_bug_saving_task():
    response = client.post("/triage", json={"text": "I get an error when saving my task."})
    assert response.status_code == 200
    assert response.json()["category"] == "bug"


def test_feature_triage():
    response = client.post("/triage", json={"text": "Please add an export to CSV feature."})
    assert response.status_code == 200
    assert response.json()["category"] == "feature"


def test_other_triage():
    response = client.post("/triage", json={"text": "Hello, I have a general question."})
    assert response.status_code == 200
    assert response.json()["category"] == "other"
    assert response.json()["confidence"] < 0.5


def test_missing_text_rejected_with_field_name():
    response = client.post("/triage", json={})
    assert response.status_code == 400
    assert "text" in response.json()["fields"]


def test_kill_switch_returns_fallback(monkeypatch):
    monkeypatch.setenv("LLM_ENABLED", "false")
    monkeypatch.setenv("LLM_STUB", "0")
    response = client.post("/triage", json={"text": "Please help with my account."})
    assert response.status_code == 200
    assert response.json()["category"] == "other"
    assert "disabled" in response.json()["reason"].lower()
