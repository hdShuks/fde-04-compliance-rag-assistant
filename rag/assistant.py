from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .generator import extractive_answer, llm_answer
from .guardrails import is_tipping_off_question, looks_like_injection, redact
from .ingest import load_corpus
from .observability import AuditLog, Metrics, Trace
from .retriever import BM25Retriever

DEFAULT_CORPUS = Path(__file__).resolve().parent.parent / "corpus"
MIN_SCORE = 1.5


@dataclass
class Citation:
    n: int
    doc_id: str
    title: str
    section: str
    version: str


@dataclass
class Answer:
    request_id: str
    answer: str
    citations: list[Citation]
    refused: bool = False
    reason: str | None = None
    flags: list[str] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)
    generator: str = "extractive"


class ComplianceAssistant:
    def __init__(self, corpus_dir: str | Path = DEFAULT_CORPUS, audit_path: str | None = None):
        self.chunks = load_corpus(corpus_dir)
        self.retriever = BM25Retriever(self.chunks)
        self.metrics = Metrics()
        self.audit = AuditLog(audit_path or os.getenv("RAG_AUDIT_LOG"))

    def ask(self, question: str, user: str, role: str, k: int = 4) -> Answer:
        rid = uuid.uuid4().hex[:12]
        trace = Trace(self.metrics)
        self.metrics.inc("requests")
        safe_q = redact(question)
        flags: list[str] = []
        if safe_q != question:
            flags.append("pii_redacted_from_question")

        if is_tipping_off_question(question):
            ans = Answer(rid, "I can't help with whether a suspicious activity report was filed or considered. Please contact Financial Crime Compliance.",
                         [], refused=True, reason="tipping_off_policy", flags=flags)
            return self._finish(ans, user, role, safe_q, trace)

        with trace.span("retrieve"):
            hits = self.retriever.search(safe_q, role, k)
        clean_hits = []
        for h in hits:
            if looks_like_injection(h.chunk.text):
                flags.append(f"injection_text_dropped:{h.chunk.chunk_id}")
                self.metrics.inc("injection_blocked")
                continue
            clean_hits.append(h)
        hits = [h for h in clean_hits if h.score >= MIN_SCORE]

        if not hits:
            self.metrics.inc("no_answer")
            ans = Answer(rid, "I couldn't find this in the policies you have access to. Please check with the policy owner.",
                         [], refused=True, reason="insufficient_evidence", flags=flags)
            return self._finish(ans, user, role, safe_q, trace)

        with trace.span("generate"):
            text = llm_answer(safe_q, hits)
            generator = "llm" if text else "extractive"
            text = text or extractive_answer(safe_q, hits)
        cites = [Citation(i, h.chunk.doc_id, h.chunk.title, h.chunk.section, h.chunk.version) for i, h in enumerate(hits, 1)]
        ans = Answer(rid, redact(text), cites, flags=flags, generator=generator)
        return self._finish(ans, user, role, safe_q, trace)

    def _finish(self, ans: Answer, user: str, role: str, question: str, trace: Trace) -> Answer:
        ans.trace = trace.spans
        if ans.refused:
            self.metrics.inc("refusals")
        self.audit.write({"request_id": ans.request_id, "user": user, "role": role, "question": question,
                          "refused": ans.refused, "reason": ans.reason, "sources": [c.doc_id for c in ans.citations],
                          "flags": ans.flags, "trace": ans.trace})
        return ans
