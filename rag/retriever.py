"""BM25 retriever with security trimming applied before ranking.

Pure Python so the demo runs anywhere. The interface (search(query, role, k)) is the
same one a vector or hybrid retriever would implement.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .ingest import Chunk

STOP = set("a an the of to and or for in on at by is are be may must with what who when how which this that it as can do does i we our".split())


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for t in toks:
        if t in STOP:
            continue
        if len(t) > 4 and t.endswith("s"):
            t = t[:-1]
        out.append(t)
    return out


@dataclass
class Hit:
    chunk: Chunk
    score: float


class BM25Retriever:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [tokenize(f"{c.title} {c.section} {c.text}") for c in chunks]
        self.tf = [Counter(d) for d in self.docs]
        self.avgdl = sum(map(len, self.docs)) / max(1, len(self.docs))
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def _score(self, q: list[str], i: int) -> float:
        tf, dl = self.tf[i], len(self.docs[i])
        s = 0.0
        for t in q:
            if t not in tf:
                continue
            f = tf[t]
            s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return s

    def search(self, query: str, role: str, k: int = 4) -> list[Hit]:
        q = tokenize(query)
        # Security trimming first: a chunk the role cannot see is never scored or returned.
        visible = [i for i, c in enumerate(self.chunks) if c.visible_to(role)]
        hits = [Hit(self.chunks[i], self._score(q, i)) for i in visible]
        hits = [h for h in hits if h.score > 0]
        return sorted(hits, key=lambda h: -h.score)[:k]
