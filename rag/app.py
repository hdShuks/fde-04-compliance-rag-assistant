"""FastAPI service. Identity comes from API keys (RAG_API_KEYS) or, in local demo mode, a demo user header.

Production would take identity and role claims from the bank's SSO (OIDC) instead.
"""
from __future__ import annotations

import os
from dataclasses import asdict

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .assistant import ComplianceAssistant

DEMO_USERS = {"priya": "ops_analyst", "marcus": "ops_approver", "elena": "compliance", "sam": "treasury", "guest": "guest"}

app = FastAPI(title="Larkspur Compliance Assistant (demo)", version="0.1.0")
assistant = ComplianceAssistant()


def _api_keys() -> dict[str, tuple[str, str]]:
    out = {}
    for item in filter(None, os.getenv("RAG_API_KEYS", "").split(",")):
        key, user, role = item.split(":")
        out[key] = (user, role)
    return out


def identity(x_api_key: str | None = Header(None), x_demo_user: str | None = Header(None)) -> tuple[str, str]:
    keys = _api_keys()
    if keys:
        if x_api_key in keys:
            return keys[x_api_key]
        raise HTTPException(401, "invalid API key")
    if x_demo_user in DEMO_USERS:  # demo mode only when no keys are configured
        return x_demo_user, DEMO_USERS[x_demo_user]
    raise HTTPException(401, "set X-Api-Key (or X-Demo-User in local demo mode)")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


@app.post("/ask")
def ask(q: Question, who: tuple[str, str] = Depends(identity)):
    return asdict(assistant.ask(q.question, user=who[0], role=who[1]))


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return assistant.metrics.prometheus()


@app.get("/health")
def health():
    return {"status": "ok", "chunks": len(assistant.chunks)}
