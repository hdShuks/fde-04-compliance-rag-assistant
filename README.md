# Compliance Knowledge Assistant (Enterprise RAG)

> FDE portfolio project 4 of 7. Enterprise RAG: an internal knowledge assistant with retrieval, security and observability, built the way a bank's risk and InfoSec teams would need to see it.

**Client (fictional):** Larkspur Bank, Payment Operations and Financial Crime Compliance.

**The problem:** analysts working payment breaks and alerts need quick, correct answers to policy questions ("what is the write-off limit for a team lead?", "what wallet risk score needs escalation?"). Today they search a wiki, ask a colleague or guess. A generic chatbot is not acceptable: it must only answer from approved policy, cite the source and version, respect who may see what, and leave an audit trail.

All policies in `corpus/` are fictional and written for this demo.

## What it does

```
$ python -m rag.cli --role ops_analyst "What is the write-off limit for a team lead?"
A recon analyst may propose a write-off but may not approve it. [1] A team lead may approve write-offs up to USD 1,000 per break. [1] ...
  [1] POL-OPS-011 v1.4 - Reconciliation Break Write-off Policy / Approval limits
trace: [{'name': 'retrieve', 'ms': 0.04}, {'name': 'generate', 'ms': 0.11}]
```

## Architecture

```mermaid
flowchart LR
    U[User via SSO / API key] --> G1[Guardrails in: PII redaction, tipping-off check]
    G1 --> R[Retriever: security trimming by role, then BM25 ranking]
    R --> G2[Guardrails: drop chunks with prompt-injection text, min evidence score]
    G2 -->|no evidence| X[Refuse and point to policy owner]
    G2 --> GEN{Generator}
    GEN -->|default| E[Extractive: cited sentences only]
    GEN -->|if model configured| L[LLM: answer only from numbered context]
    E --> O[Response with citations + trace]
    L --> O
    O --> A[(Audit log JSONL: user, role, redacted question, sources, flags)]
    O --> M[/metrics: requests, refusals, injections blocked, p50/p95 latency/]
```

## Security controls

| Control | Where |
|---|---|
| Document-level access control: chunks a role cannot see are never scored or returned | `rag/retriever.py` |
| Restricted content (SAR procedure) visible to `compliance` only | `corpus/sar-filing-procedure.md` front matter |
| AML tipping-off rule: questions about whether a SAR was filed are refused | `rag/guardrails.py` |
| PII redaction of questions, answers and audit records (accounts, IBANs, wallets, emails) | `rag/guardrails.py` |
| Indirect prompt-injection defence: retrieved text that tries to give orders is dropped and flagged | `rag/guardrails.py` |
| Refuse when evidence is weak instead of guessing | `MIN_SCORE` in `rag/assistant.py` |
| Identity from API keys; demo header works only when no keys are configured | `rag/app.py` |

`corpus/data-handling.md` contains a deliberately planted injection line to prove the defence works.

## Observability
- Per-request trace with span timings (retrieve, generate)
- Prometheus-style `/metrics`: request, refusal, no-answer and injection counters, p50/p95 latency
- Append-only JSONL audit log with redacted questions and cited document IDs

## Quality gate
`eval/golden.jsonl` holds 10 questions with the expected source document and answer fact. `python -m eval.run_eval` reports hit@1, hit@4 and answer accuracy, and CI fails below the thresholds. Current: hit@1 1.0, hit@4 1.0, answer contains expected fact 1.0. Project 6 generalizes this into a full evaluation harness.

## Run it

```bash
pip install -r requirements.txt
pytest -q                                   # 14 tests
uvicorn rag.app:app --reload
curl -s localhost:8000/ask -H "X-Demo-User: priya" -H "Content-Type: application/json" \
  -d '{"question":"What wallet risk score requires escalation on the stablecoin rail?"}'
curl -s localhost:8000/metrics
```

Optional model-written answers:

```bash
export ANTHROPIC_API_KEY=...   # never commit
export ANTHROPIC_MODEL=...     # the model your organization approved
```

## Why these choices
- **BM25 first.** Policy questions are keyword-heavy (limits, codes, thresholds), and BM25 is transparent and dependency-free. The `search(query, role, k)` interface is ready for a hybrid vector retriever.
- **Extractive by default.** In a regulated setting the safest first release quotes policy verbatim with citations. Generation is a switch, not a dependency.
- **Security trimming before ranking,** so restricted text can never leak through scores, snippets or the model's context.

## Part of a 7-project FDE portfolio
Project 5's exception agent calls this assistant as a tool to check what policy allows before it proposes an action.
