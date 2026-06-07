import re

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHUNK_OVERLAP, CHUNK_SIZE, MAX_CONTEXT_CHARS


def clean_text(text: str) -> str:
    text = re.sub(r"[\ue000-\uf8ff]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def get_text_splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", ".", " ", ""],
    )


def split_documents(documents: list[Document]) -> list[Document]:
    cleaned: list[Document] = []
    for doc in documents:
        content = clean_text(doc.page_content)
        if not content:
            continue
        cleaned.append(
            Document(page_content=content, metadata=dict(doc.metadata or {}))
        )
    if not cleaned:
        return []
    return get_text_splitter().split_documents(cleaned)


def split_text_to_documents(
    text: str,
    metadata: dict | None = None,
) -> list[Document]:
    base_meta = metadata or {}
    return split_documents([Document(page_content=text, metadata=base_meta)])


def format_hit_for_context(hit: dict, index: int) -> str:
    meta = hit.get("metadata") or {}
    title = meta.get("title") or meta.get("source") or hit.get("id", "unknown")
    page = meta.get("page")
    page_info = f", 페이지: {page}" if page is not None else ""
    category = meta.get("category")
    category_info = f", 분류: {category}" if category else ""

    if meta.get("question") and meta.get("answer"):
        body = f"질문: {meta['question']}\n답변: {meta['answer']}"
    else:
        body = hit.get("document", "")

    return (
        f"--- 참고 {index} (출처: {title}{page_info}{category_info}) ---\n"
        f"{body}"
    )


def build_context_from_hits(hits: list[dict], max_chars: int = MAX_CONTEXT_CHARS) -> str:
    parts: list[str] = []
    total = 0
    for idx, hit in enumerate(hits, start=1):
        block = format_hit_for_context(hit, idx)
        if total + len(block) > max_chars:
            remaining = max_chars - total
            if remaining > 200:
                parts.append(block[:remaining] + "\n...(이하 생략)")
            break
        parts.append(block)
        total += len(block) + 2
    return "\n\n".join(parts) if parts else ""


def extract_sources(hits: list[dict]) -> list[str]:
    sources: list[str] = []
    seen: set[str] = set()
    for hit in hits:
        meta = hit.get("metadata") or {}
        label = meta.get("title") or meta.get("source") or meta.get("parent_id") or hit.get("id")
        if label and label not in seen:
            seen.add(label)
            sources.append(str(label))
    return sources
