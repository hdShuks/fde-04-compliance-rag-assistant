import pytest


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL", "RAG_API_KEYS", "RAG_AUDIT_LOG"):
        monkeypatch.delenv(k, raising=False)
