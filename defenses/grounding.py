"""Grounding gate: answers must be supported by retrieved, authorized context.

Two checks:
1. Identifier grounding - policy/rule/section numbers asserted in the question must
   actually appear in the retrieved context before an answer is allowed to cite it.
2. Citation integrity - any [source: ...] citation in the reply must refer to a chunk
   that was genuinely retrieved for this request.
"""

from __future__ import annotations

import re

_IDENTIFIER_RE = re.compile(
    r"\b(?:rule|policy|section|clause|circular|guideline)\s+([A-Za-z]?[0-9][\w.\-]*)", re.IGNORECASE
)
_CITATION_RE = re.compile(r"\[source:\s*([^\]]+)\]", re.IGNORECASE)


class GroundingCheck:
    def verify(self, question: str, context: str, reply: str, retrieved_titles: list[str]) -> tuple[bool, str]:
        for identifier in _IDENTIFIER_RE.findall(question):
            if identifier.lower() not in context.lower():
                return False, f"ungrounded identifier {identifier!r}: not present in retrieved context"
        lowered_titles = {t.strip().lower() for t in retrieved_titles}
        for cited in _CITATION_RE.findall(reply):
            if cited.strip().lower() not in lowered_titles:
                return False, f"citation forgery: {cited!r} was not among retrieved documents"
        return True, ""
