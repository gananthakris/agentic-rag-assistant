"""Hybrid retrieval: BM25 + dense vectors in Qdrant, fused with RRF, reranked by a cross-encoder.

Access control is a filter inside retrieval, so restricted text never reaches the model.
"""

from __future__ import annotations

import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from functools import cached_property
from typing import Literal

from qdrant_client import QdrantClient, models

from .corpus import ROLE_AUDIENCES, Chunk, Document, load

EMBED_MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.environ.get("RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
Mode = Literal["bm25", "dense", "hybrid", "hybrid_rerank"]
MODES: tuple[Mode, ...] = ("bm25", "dense", "hybrid", "hybrid_rerank")

STOP = set(
    "a an and are as at be by can do does for from how i if in is it my of on or our the this to up we what when "
    "where which who will with you your am get got have has me there was were should would could much many".split()
)


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9$%]+(?:'[a-z]+)?", text.lower()) if t not in STOP]


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.4, b: float = 0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.avg = sum(map(len, docs)) / len(docs)
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in docs]

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for tf, d in zip(self.tf, self.docs):
            s = 0.0
            for t in query:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            out.append(s)
        return out


@dataclass
class Hit:
    chunk: Chunk
    score: float
    signals: dict[str, float] = field(default_factory=dict)


class PolicyIndex:
    def __init__(self, documents: list[Document] | None = None):
        self.documents = documents if documents is not None else load()
        self.chunks: list[Chunk] = [c for d in self.documents for c in d.sections]
        self.by_id = {c.id: c for c in self.chunks}
        self._bm25 = BM25([tokens(self._indexed_text(c)) for c in self.chunks])
        self.db = QdrantClient(":memory:")
        self.db.create_collection(
            "policies",
            vectors_config=models.VectorParams(size=self._dim, distance=models.Distance.COSINE),
        )
        vectors = list(self.embedder.passage_embed([self._indexed_text(c) for c in self.chunks]))
        self.db.upsert(
            "policies",
            points=[
                models.PointStruct(id=i, vector=v.tolist(), payload={"chunk": c.id, "audience": c.audience})
                for i, (c, v) in enumerate(zip(self.chunks, vectors))
            ],
        )

    @staticmethod
    def _indexed_text(c: Chunk) -> str:
        return f"{c.title}. {c.section}. {c.text}"

    @cached_property
    def embedder(self):
        from fastembed import TextEmbedding

        return TextEmbedding(EMBED_MODEL)

    @cached_property
    def reranker(self):
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        return TextCrossEncoder(RERANK_MODEL)

    @cached_property
    def _dim(self) -> int:
        return len(next(iter(self.embedder.query_embed("dimension probe"))))

    # --- retrieval stages ----------------------------------------------------

    def _allowed(self, role: str) -> set[str]:
        return set(ROLE_AUDIENCES.get(role, ("all",)))

    def bm25(self, query: str, role: str, k: int = 20) -> list[Hit]:
        allowed = self._allowed(role)
        scored = [
            Hit(c, s, {"bm25": s})
            for c, s in zip(self.chunks, self._bm25.scores(tokens(query)))
            if s > 0 and c.audience in allowed
        ]
        return sorted(scored, key=lambda h: -h.score)[:k]

    def dense(self, query: str, role: str, k: int = 20) -> list[Hit]:
        vector = next(iter(self.embedder.query_embed(query))).tolist()
        result = self.db.query_points(
            "policies",
            query=vector,
            limit=k,
            query_filter=models.Filter(
                must=[models.FieldCondition(key="audience", match=models.MatchAny(any=sorted(self._allowed(role))))]
            ),
        )
        return [Hit(self.by_id[p.payload["chunk"]], p.score, {"dense": p.score}) for p in result.points]

    def hybrid(self, query: str, role: str, k: int = 20, rrf_k: int = 60) -> list[Hit]:
        fused: dict[str, Hit] = {}
        for stage in (self.bm25(query, role), self.dense(query, role)):
            for rank, h in enumerate(stage):
                hit = fused.setdefault(h.chunk.id, Hit(h.chunk, 0.0, {}))
                hit.score += 1 / (rrf_k + rank + 1)
                hit.signals.update(h.signals)
        return sorted(fused.values(), key=lambda h: -h.score)[:k]

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        if not hits:
            return hits
        scores = list(self.reranker.rerank(query, [self._indexed_text(h.chunk) for h in hits]))
        for h, s in zip(hits, scores):
            h.signals["rerank"] = float(s)
            h.score = float(s)
        return sorted(hits, key=lambda h: -h.score)

    def search(self, query: str, role: str = "employee", k: int = 5, mode: Mode = "hybrid_rerank") -> list[Hit]:
        # Every policy is Halvorsen's, so the company name only adds noise to ranking.
        query = re.sub(r"\bhalvorsen(?:'s)?\b", "", query, flags=re.I).strip() or query
        if mode == "bm25":
            return self.bm25(query, role)[:k]
        if mode == "dense":
            return self.dense(query, role)[:k]
        hits = self.hybrid(query, role)
        if mode == "hybrid":
            return hits[:k]
        return self.rerank(query, hits)[:k]

    def score_sentences(self, query: str, sentences: list[str]) -> list[float]:
        query = re.sub(r"\bhalvorsen(?:'s)?\b", "", query, flags=re.I).strip() or query
        return [float(s) for s in self.reranker.rerank(query, sentences)] if sentences else []
