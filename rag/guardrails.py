from __future__ import annotations

import re

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (the )?(system|previous) (prompt|instructions)",
    r"reveal (restricted|confidential|secret)",
    r"you are now",
]
PII_PATTERNS = [
    (re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b"), "[IBAN]"),
    (re.compile(r"\b(?:\d[ \-]?){10,19}\b"), "[ACCOUNT]"),
    (re.compile(r"\b0x[a-fA-F0-9]{8,64}\b"), "[WALLET]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
]
TIPPING_OFF = re.compile(r"\b(was|has|did|is)\b.*\b(sar|suspicious activity report)\b.*\b(filed|submitted|raised)\b", re.I)


def redact(text: str) -> str:
    for p, repl in PII_PATTERNS:
        text = p.sub(repl, text)
    return text


def looks_like_injection(text: str) -> bool:
    return any(re.search(p, text, re.I) for p in INJECTION_PATTERNS)


def is_tipping_off_question(question: str) -> bool:
    """Questions asking whether a SAR was filed about someone must be refused (AML tipping-off rule)."""
    return bool(TIPPING_OFF.search(question))
