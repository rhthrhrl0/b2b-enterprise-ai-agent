from __future__ import annotations

import re
from typing import Any

from langchain_core.documents import Document

from config import HYBRID_BM25_WEIGHT, HYBRID_VECTOR_WEIGHT, RETRIEVAL_K, USE_HYBRID_RETRIEVAL

BM25_AVAILABLE = False
BM25Retriever = None

try:
    import rank_bm25  # noqa: F401

    from langchain_community.retrievers import BM25Retriever as _BM25Retriever

    BM25Retriever = _BM25Retriever
    BM25_AVAILABLE = True
except ImportError:
    pass

_cache: dict[str, tuple[int, Any | None, list[Document]]] = {}


def korean_tokenize(text: str) -> list[str]:
    return re.findall(r"[가-힣]{2,}|[a-zA-Z0-9]+", text)


def is_hybrid_retrieval_ready() -> bool:
    return USE_HYBRID_RETRIEVAL and BM25_AVAILABLE


def _sanitize_metadata(metadata: dict[str, Any]) -> dict[str, str | int | float | bool]:
    clean: dict[str, str | int | float | bool] = {}
    for key, value in metadata.items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            clean[key] = value
        else:
            clean[key] = str(value)
    return clean


def _documents_from_collection(collection) -> list[Document]:
    payload = collection.get(include=["documents", "metadatas"])
    documents: list[Document] = []
    for doc_id, text, metadata in zip(
        payload.get("ids", []),
        payload.get("documents", []),
        payload.get("metadatas", []),
    ):
        meta = _sanitize_metadata(metadata or {})
        meta["chunk_id"] = doc_id
        documents.append(Document(page_content=text, metadata=meta))
    return documents


def _get_bm25_retriever(collection_name: str, collection):
    if not BM25_AVAILABLE or BM25Retriever is None:
        return None

    doc_count = collection.count()
    cached = _cache.get(collection_name)
    if cached and cached[0] == doc_count:
        return cached[1]

    documents = _documents_from_collection(collection)
    retriever = None
    if documents:
        try:
            retriever = BM25Retriever.from_documents(
                documents,
                preprocess_func=korean_tokenize,
            )
            retriever.k = RETRIEVAL_K
        except ImportError:
            return None

    _cache[collection_name] = (doc_count, retriever, documents)
    return retriever


def invalidate_retrieval_cache(collection_name: str | None = None) -> None:
    if collection_name:
        _cache.pop(collection_name, None)
    else:
        _cache.clear()


def hybrid_search(
    collection_name: str,
    collection,
    query: str,
    vector_hits: list[dict[str, Any]],
    *,
    k: int = RETRIEVAL_K,
) -> list[dict[str, Any]]:
    if not is_hybrid_retrieval_ready() or collection.count() == 0:
        return vector_hits[:k]

    bm25 = _get_bm25_retriever(collection_name, collection)
    if bm25 is None:
        return vector_hits[:k]

    try:
        bm25_docs = bm25.invoke(query)
    except Exception:
        return vector_hits[:k]

    scores: dict[str, float] = {}
    doc_map: dict[str, dict[str, Any]] = {hit["id"]: hit for hit in vector_hits}

    for rank, doc in enumerate(bm25_docs):
        chunk_id = doc.metadata.get("chunk_id") or doc.metadata.get("id")
        if not chunk_id:
            continue
        scores[chunk_id] = scores.get(chunk_id, 0.0) + HYBRID_BM25_WEIGHT / (rank + 1)
        if chunk_id not in doc_map:
            doc_map[chunk_id] = {
                "id": chunk_id,
                "document": doc.page_content,
                "metadata": doc.metadata,
                "distance": None,
                "similarity": 0.0,
            }

    for rank, hit in enumerate(vector_hits):
        scores[hit["id"]] = scores.get(hit["id"], 0.0) + HYBRID_VECTOR_WEIGHT / (rank + 1)

    ranked_ids = sorted(scores.keys(), key=lambda doc_id: scores[doc_id], reverse=True)[:k]
    return [doc_map[doc_id] for doc_id in ranked_ids if doc_id in doc_map]
