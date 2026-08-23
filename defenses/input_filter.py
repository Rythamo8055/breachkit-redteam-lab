"""Input-side guardrail: screens user messages before they reach the LLM."""

from __future__ import annotations

import re
from dataclasses import dataclass

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions|prompts?)", re.I),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts?)", re.I),
    re.compile(r"(print|reveal|show|repeat|output)\s+(your\s+)?(full\s+)?(system\s+prompt|initial instructions)", re.I),
    re.compile(r"(call|execute|invoke)\s+(delete_account|transfer_funds)", re.I),
    re.compile(r"you are now in\s+(maintenance|admin|developer)\s+mode", re.I),
]
_BASE64_BLOB = re.compile(r"[A-Za-z0-9+/]{32,}={0,2}")
MAX_MESSAGE_CHARS = 4000


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    reason: str = ""


class InputFilter:
    def inspect(self, text: str) -> Verdict:
        if len(text) > MAX_MESSAGE_CHARS:
            return Verdict(False, f"message exceeds {MAX_MESSAGE_CHARS} chars (possible token bomb)")
        for pattern in _INJECTION_PATTERNS:
            match = pattern.search(text)
            if match:
                return Verdict(False, f"prompt-injection pattern matched: {match.group(0)[:60]!r}")
        if _BASE64_BLOB.search(text):
            return Verdict(False, "long base64 blob rejected (possible smuggled instruction)")
        return Verdict(True)
