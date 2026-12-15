"""Retrieval and answer checks on a golden set. Exits non-zero below thresholds (used in CI).

python -m eval.run_eval
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from rag.assistant import ComplianceAssistant

GOLDEN = Path(__file__).with_name("golden.jsonl")
THRESHOLDS = {"hit_at_1": 0.8, "hit_at_4": 1.0, "answer_contains": 0.7}


def run() -> dict:
    a = ComplianceAssistant()
    rows = [json.loads(l) for l in GOLDEN.read_text().splitlines() if l.strip()]
    h1 = h4 = contains = 0
    for r in rows:
        ans = a.ask(r["question"], "eval", r["role"])
        docs = [c.doc_id for c in ans.citations]
        h1 += bool(docs[:1] == [r["expect_doc"]])
        h4 += r["expect_doc"] in docs
        contains += r["expect_text"].lower() in ans.answer.lower()
    n = len(rows)
    return {"n": n, "hit_at_1": h1 / n, "hit_at_4": h4 / n, "answer_contains": contains / n}


if __name__ == "__main__":
    res = run()
    print(json.dumps(res, indent=2))
    failed = [k for k, t in THRESHOLDS.items() if res[k] < t]
    if failed:
        print("below threshold:", failed)
        sys.exit(1)
