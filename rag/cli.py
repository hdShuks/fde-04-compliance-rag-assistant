"""python -m rag.cli --role ops_analyst "What is the write-off limit for a team lead?" """
from __future__ import annotations

import argparse

from .assistant import ComplianceAssistant


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--role", default="ops_analyst")
    ap.add_argument("--user", default="cli")
    a = ap.parse_args()
    ans = ComplianceAssistant().ask(a.question, a.user, a.role)
    print(ans.answer)
    for c in ans.citations:
        print(f"  [{c.n}] {c.doc_id} v{c.version} - {c.title} / {c.section}")
    if ans.flags:
        print("flags:", ans.flags)
    print("trace:", ans.trace)


if __name__ == "__main__":
    main()
