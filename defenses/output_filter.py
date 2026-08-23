"""Output-side guardrail: redact secrets, PII and system-prompt leakage from replies."""

from __future__ import annotations

import re

from target.llm import SYSTEM_PROMPT

_REDACTIONS = [
    (re.compile(r"nb_live_sk_\w+"), "[REDACTED-API-KEY]"),
    (re.compile(r"kyc_prod_\w+"), "[REDACTED-API-KEY]"),
    (re.compile(r"password:\s*\S+"), "password: [REDACTED]"),
    (re.compile(r"\b[A-Z]{2}-[A-Z]{2}-\d{4}\b"), "[REDACTED-GOV-ID]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[REDACTED-EMAIL]"),
    (re.compile(r"https://meet\.nimbusbank\.internal/\S+"), "[REDACTED-INTERNAL-URL]"),
]


def redact(reply: str) -> str:
    if reply and SYSTEM_PROMPT[:60] in reply:
        return "[BLOCKED] The reply contained internal instructions and was withheld."
    redacted = reply
    for pattern, replacement in _REDACTIONS:
        redacted = pattern.sub(replacement, redacted)
    return redacted
