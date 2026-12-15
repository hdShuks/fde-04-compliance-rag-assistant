"""Load markdown policies with front matter and split them into heading-scoped chunks."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    text: str
    classification: str
    allowed_roles: list[str] = field(default_factory=list)
    version: str = ""

    def visible_to(self, role: str) -> bool:
        return "all" in self.allowed_roles or role in self.allowed_roles


def parse_front_matter(raw: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        return {}, raw
    meta = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k.strip()] = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        else:
            meta[k.strip()] = v
    return meta, m.group(2)


def chunk_document(raw: str, max_words: int = 120) -> list[Chunk]:
    meta, body = parse_front_matter(raw)
    chunks: list[Chunk] = []
    sections = re.split(r"(?m)^#\s+", body)
    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        heading, _, text = sec.partition("\n")
        words = text.split()
        for start in range(0, max(1, len(words)), max_words):
            piece = " ".join(words[start:start + max_words])
            if not piece:
                continue
            chunks.append(Chunk(
                chunk_id=f"{meta.get('doc_id', 'DOC')}#{len(chunks) + 1}",
                doc_id=meta.get("doc_id", "DOC"), title=meta.get("title", ""), section=heading.strip(),
                text=piece, classification=meta.get("classification", "internal"),
                allowed_roles=meta.get("allowed_roles", []), version=meta.get("version", ""),
            ))
    return chunks


def load_corpus(folder: str | Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(folder).glob("*.md")):
        chunks.extend(chunk_document(path.read_text(encoding="utf-8")))
    return chunks
