from functools import lru_cache
from typing import Any

import chromadb
from chromadb.config import Settings
from langchain_core.documents import Document

from config import (
    CHROMA_PERSIST_DIR,
    MANUAL_COLLECTION,
    RETRIEVAL_K,
    TICKET_HISTORY_COLLECTION,
)
from llm.factory import get_embeddings
from services.chunking import split_documents, split_text_to_documents
from services.retrieval import hybrid_search, invalidate_retrieval_cache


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


class ChromaClient:
    def __init__(self) -> None:
        self._client = chromadb.PersistentClient(
            path=CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        self._embeddings = get_embeddings()
        self.manual = self._client.get_or_create_collection(name=MANUAL_COLLECTION)
        self.ticket_history = self._client.get_or_create_collection(
            name=TICKET_HISTORY_COLLECTION
        )

    def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        return self._embeddings.embed_documents(texts)

    def _embed_query(self, text: str) -> list[float]:
        return self._embeddings.embed_query(text)

    def upsert_document_chunks(
        self,
        collection: chromadb.Collection,
        collection_name: str,
        parent_id: str,
        documents: list[Document],
        extra_metadata: dict[str, Any] | None = None,
    ) -> int:
        self.delete_by_parent(collection, collection_name, parent_id)

        chunks = split_documents(documents)
        if not chunks:
            return 0

        ids: list[str] = []
        texts: list[str] = []
        metadatas: list[dict[str, str | int | float | bool]] = []

        for index, chunk in enumerate(chunks):
            chunk_id = f"{parent_id}-chunk-{index}"
            page = chunk.metadata.get("page")
            prefix = f"[페이지 {page}]\n" if page else ""
            meta = {
                "parent_id": parent_id,
                "chunk_index": index,
                **(chunk.metadata or {}),
                **(extra_metadata or {}),
            }
            ids.append(chunk_id)
            texts.append(f"{prefix}{chunk.page_content}")
            metadatas.append(_sanitize_metadata(meta))

        embeddings = self._embed_texts(texts)
        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        invalidate_retrieval_cache(collection_name)
        return len(ids)

    def upsert_manual_from_documents(
        self,
        parent_id: str,
        documents: list[Document],
        metadata: dict[str, Any] | None = None,
    ) -> int:
        return self.upsert_document_chunks(
            self.manual,
            MANUAL_COLLECTION,
            parent_id,
            documents,
            extra_metadata=metadata,
        )

    def upsert_manual_text(
        self,
        parent_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        documents = split_text_to_documents(text, metadata=metadata or {})
        return self.upsert_document_chunks(
            self.manual,
            MANUAL_COLLECTION,
            parent_id,
            documents,
            extra_metadata=metadata,
        )

    def delete_by_parent(
        self,
        collection: chromadb.Collection,
        collection_name: str,
        parent_id: str,
    ) -> None:
        try:
            existing = collection.get(where={"parent_id": parent_id}, include=[])
            if existing.get("ids"):
                collection.delete(ids=existing["ids"])
        except Exception:
            pass

        try:
            collection.delete(ids=[parent_id])
        except Exception:
            pass

        invalidate_retrieval_cache(collection_name)

    def delete_manual(self, parent_id: str) -> None:
        self.delete_by_parent(self.manual, MANUAL_COLLECTION, parent_id)

    def search_manual(self, query: str, n_results: int = RETRIEVAL_K) -> list[dict[str, Any]]:
        vector_hits = self._vector_search(self.manual, query, n_results)
        return hybrid_search(MANUAL_COLLECTION, self.manual, query, vector_hits, k=n_results)

    def upsert_ticket_history(
        self,
        parent_id: str,
        question: str,
        answer: str,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        self.delete_by_parent(self.ticket_history, TICKET_HISTORY_COLLECTION, parent_id)

        meta = metadata or {}
        title = meta.get("title", "")
        search_text = f"제목: {title}\n질문: {question}".strip()
        chunk_id = f"{parent_id}-chunk-0"
        chunk_meta = _sanitize_metadata(
            {
                "parent_id": parent_id,
                "chunk_index": 0,
                "question": question,
                "answer": answer,
                "title": title,
                **meta,
            }
        )
        embedding = self._embed_query(search_text)
        self.ticket_history.upsert(
            ids=[chunk_id],
            documents=[search_text],
            embeddings=[embedding],
            metadatas=[chunk_meta],
        )
        invalidate_retrieval_cache(TICKET_HISTORY_COLLECTION)
        return 1

    def delete_ticket_history(self, parent_id: str) -> None:
        self.delete_by_parent(self.ticket_history, TICKET_HISTORY_COLLECTION, parent_id)

    def search_ticket_history(
        self, query: str, n_results: int = RETRIEVAL_K
    ) -> list[dict[str, Any]]:
        vector_hits = self._vector_search(self.ticket_history, query, n_results)
        return hybrid_search(
            TICKET_HISTORY_COLLECTION,
            self.ticket_history,
            query,
            vector_hits,
            k=n_results,
        )

    def list_parent_documents(self, collection: chromadb.Collection) -> list[dict[str, Any]]:
        payload = collection.get(include=["metadatas"])
        parents: dict[str, dict[str, Any]] = {}
        for doc_id, metadata in zip(payload.get("ids", []), payload.get("metadatas", [])):
            meta = metadata or {}
            parent_id = meta.get("parent_id") or doc_id
            entry = parents.setdefault(
                parent_id,
                {
                    "parent_id": parent_id,
                    "title": meta.get("title") or meta.get("source") or parent_id,
                    "category": meta.get("category"),
                    "chunk_count": 0,
                },
            )
            entry["chunk_count"] += 1
        return sorted(parents.values(), key=lambda item: item["parent_id"])

    def count_manual_chunks(self) -> int:
        return self.manual.count()

    def count_ticket_history_chunks(self) -> int:
        return self.ticket_history.count()

    def _vector_search(
        self,
        collection: chromadb.Collection,
        query: str,
        n_results: int,
    ) -> list[dict[str, Any]]:
        if collection.count() == 0:
            return []

        query_embedding = self._embed_query(query)
        fetch_k = min(max(n_results * 3, n_results), collection.count())
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=fetch_k,
            include=["documents", "metadatas", "distances"],
        )

        items: list[dict[str, Any]] = []
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        ids = result.get("ids", [[]])[0]

        for doc_id, document, metadata, distance in zip(ids, documents, metadatas, distances):
            similarity = max(0.0, 1 - distance) if distance is not None else 0.0
            items.append(
                {
                    "id": doc_id,
                    "document": document,
                    "metadata": metadata or {},
                    "distance": distance,
                    "similarity": similarity,
                }
            )
        return items


@lru_cache(maxsize=1)
def get_chroma_client() -> ChromaClient:
    return ChromaClient()


def reset_chroma_client_cache() -> None:
    get_chroma_client.cache_clear()
    invalidate_retrieval_cache()
