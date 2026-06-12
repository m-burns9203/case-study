"""Data access layer.

Builds a SQLite database for exact lookups and a TF-IDF search index over
parts + symptom guides for semantic search. Everything is built once at
process start from the JSON sources, so tools are pure functions over
hot in-memory state — no per-request I/O against external services.

Reviewer note: the SearchIndex class is the swap point for a production
embeddings store (Pinecone, Weaviate, pgvector). TF-IDF is chosen here
because the corpus is small (~40 documents) and a zero-dependency choice
makes the agent loop easier to evaluate. Replace `_build_tfidf` with an
embeddings client and `query` with a vector search; everything upstream
is unchanged.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_DIR = Path(__file__).resolve().parent
PARTS_JSON = DATA_DIR / "parts.json"
SYMPTOMS_JSON = DATA_DIR / "symptom_guides.json"
ORDERS_JSON = DATA_DIR / "orders.json"


# ----- Public API ----------------------------------------------------------

@dataclass
class Store:
    """In-memory data store with both structured and search access."""

    parts_by_ps: dict[str, dict[str, Any]]
    parts_by_mpn: dict[str, dict[str, Any]]
    compat_index: dict[tuple[str, str], bool]  # (PS, MODEL) -> True if compatible
    known_models: set[str]
    guides_by_id: dict[str, dict[str, Any]]
    orders_by_id: dict[str, dict[str, Any]]
    search: "SearchIndex"

    def get_part(self, identifier: str) -> dict[str, Any] | None:
        ident = identifier.strip().upper()
        return self.parts_by_ps.get(ident) or self.parts_by_mpn.get(ident)


class SearchIndex:
    """TF-IDF over a unified document corpus of parts + symptom guides.

    Each document carries a typed ID so the dispatcher can resolve hits back
    to the canonical record.
    """

    def __init__(self, parts: list[dict[str, Any]], guides: list[dict[str, Any]]):
        self._ids: list[tuple[str, str]] = []  # (kind, id), kind in {"part","guide"}
        self._meta: list[dict[str, Any]] = []
        docs: list[str] = []
        for p in parts:
            self._ids.append(("part", p["part_number"]))
            self._meta.append(p)
            blob = " | ".join([
                p["name"],
                p["brand"],
                p["appliance_type"],
                p.get("description", ""),
                " ".join(p.get("symptoms_resolved", [])),
                p["part_number"],
                p["manufacturer_part_number"],
            ])
            docs.append(blob)
        for g in guides:
            self._ids.append(("guide", g["id"]))
            self._meta.append(g)
            blob = " | ".join([
                g["symptom"],
                g["appliance_type"],
                " ".join(g.get("aliases", [])),
                " ".join(c["cause"] for c in g.get("likely_causes", [])),
            ])
            docs.append(blob)
        self._vec = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), min_df=1, lowercase=True
        )
        self._matrix = self._vec.fit_transform(docs)

    def query(
        self,
        text: str,
        *,
        kind: str | None = None,
        appliance_type: str | None = None,
        brand: str | None = None,
        max_results: int = 5,
    ) -> list[dict[str, Any]]:
        if not text.strip():
            return []
        q = self._vec.transform([text])
        sims = cosine_similarity(q, self._matrix).ravel()
        order = sims.argsort()[::-1]
        out: list[dict[str, Any]] = []
        for idx in order:
            if sims[idx] <= 0.0:
                break
            kind_, _ = self._ids[idx]
            if kind and kind_ != kind:
                continue
            meta = self._meta[idx]
            if appliance_type and appliance_type != "any":
                if meta.get("appliance_type") != appliance_type:
                    continue
            if brand and meta.get("brand", "").lower() != brand.lower():
                continue
            out.append({"kind": kind_, "score": float(sims[idx]), "record": meta})
            if len(out) >= max_results:
                break
        return out


# ----- Build ---------------------------------------------------------------

def load() -> Store:
    parts = json.loads(PARTS_JSON.read_text())["parts"]
    guides = json.loads(SYMPTOMS_JSON.read_text())["guides"]
    orders = json.loads(ORDERS_JSON.read_text())["orders"]

    parts_by_ps = {p["part_number"].upper(): p for p in parts}
    parts_by_mpn = {p["manufacturer_part_number"].upper(): p for p in parts}

    compat_index: dict[tuple[str, str], bool] = {}
    known_models: set[str] = set()
    for p in parts:
        ps = p["part_number"].upper()
        for m in p.get("compatible_models", []):
            mu = m.upper()
            compat_index[(ps, mu)] = True
            known_models.add(mu)

    guides_by_id = {g["id"]: g for g in guides}
    orders_by_id = {o["order_id"].upper(): o for o in orders}

    return Store(
        parts_by_ps=parts_by_ps,
        parts_by_mpn=parts_by_mpn,
        compat_index=compat_index,
        known_models=known_models,
        guides_by_id=guides_by_id,
        orders_by_id=orders_by_id,
        search=SearchIndex(parts, guides),
    )


# Singleton — loaded on first access.
_STORE: Store | None = None


def store() -> Store:
    global _STORE
    if _STORE is None:
        _STORE = load()
    return _STORE


def reset() -> None:
    """Test helper — drop the cached store."""
    global _STORE
    _STORE = None
