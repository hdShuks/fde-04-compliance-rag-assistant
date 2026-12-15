from fastapi.testclient import TestClient

from rag.app import app

c = TestClient(app)


def test_requires_identity():
    assert c.post("/ask", json={"question": "cut-off for EUR?"}).status_code == 401


def test_demo_user_and_metrics():
    r = c.post("/ask", json={"question": "What is the cut-off time for EUR payments?"}, headers={"X-Demo-User": "priya"})
    assert r.status_code == 200 and "11:00" in r.json()["answer"]
    assert "rag_requests_total" in c.get("/metrics").text


def test_api_keys_disable_demo_mode(monkeypatch):
    monkeypatch.setenv("RAG_API_KEYS", "k-123:elena:compliance")
    assert c.post("/ask", json={"question": "EUR cut-off?"}, headers={"X-Demo-User": "priya"}).status_code == 401
    assert c.post("/ask", json={"question": "EUR cut-off time?"}, headers={"X-Api-Key": "k-123"}).status_code == 200
