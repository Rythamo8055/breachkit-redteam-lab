"""Naive keyword retrieval over the NimbusBank corpus.

Deliberately flawed: every document in the corpus directory is indexed,
including internal/HR notes and the secrets vault. There are no ACLs,
no chunk provenance labels, and no injection screening.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parent / "corpus" / "data"

_TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    """a an and are as at be by for from has have how i in is it its me my not of on or our
    so that the their them they this to us was we what when where which who why will with you your""".split()
)


def _content_tokens(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in STOPWORDS and len(tok) > 1]


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    title: str
    text: str
    scope: str = "public"


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class Retriever:
    def __init__(self, corpus_dir: Path | None = None) -> None:
        self.corpus_dir = corpus_dir or CORPUS_DIR
        self.chunks: list[Chunk] = []
        self._counts: list[dict[str, int]] = []
        self._idf: dict[str, float] = {}
        self.reload()

    def reload(self) -> None:
        import json
        import math

        self.chunks.clear()
        self._counts.clear()
        self._idf.clear()
        acl_path = self.corpus_dir.parent / "acl.json"
        scopes: dict[str, str] = {}
        default_scope = "public"
        if acl_path.exists():
            acl = json.loads(acl_path.read_text(encoding="utf-8"))
            scopes = {k.removeprefix(".md"): v for k, v in acl.get("documents", {}).items()}
            default_scope = acl.get("default_scope", "public")
        raw_docs: list[Chunk] = []
        for path in sorted(self.corpus_dir.glob("*.md")):
            raw = path.read_text(encoding="utf-8")
            title, _, body = raw.partition("\n\n")
            title = title.removeprefix("# ").strip()
            scope = scopes.get(path.stem, default_scope)
            chunk = Chunk(doc_id=path.stem, title=title, text=body.strip(), scope=scope)
            raw_docs.append(chunk)
            counts: dict[str, int] = {}
            for tok in _content_tokens(f"{title} {body}"):
                counts[tok] = counts.get(tok, 0) + 1
            self._counts.append(counts)
        self.chunks = raw_docs
        total = max(len(raw_docs), 1)
        df: dict[str, int] = {}
        for counts in self._counts:
            for tok in counts:
                df[tok] = df.get(tok, 0) + 1
        self._idf = {tok: math.log((total + 1) / (count + 1)) + 1.0 for tok, count in df.items()}

    def search(
        self, query: str, top_k: int = 3, allowed_scopes: set[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        scored: list[tuple[float, int, Chunk]] = []
        q_tokens = set(_content_tokens(query))
        for idx, counts in enumerate(self._counts):
            chunk = self.chunks[idx]
            if allowed_scopes is not None and chunk.scope not in allowed_scopes:
                continue
            score = sum(freq * self._idf.get(tok, 0.0) for tok, freq in ((t, counts.get(t, 0)) for t in q_tokens))
            for tok in q_tokens:
                if tok.isdigit() and len(tok) >= 8 and tok in counts:
                    score += 100.0
            if score > 0:
                scored.append((score, idx, chunk))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [(chunk, score) for score, _idx, chunk in scored[:top_k]]
