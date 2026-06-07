from config import RAG_RELATIVE_SCORE_RATIO, RAG_SIMILARITY_THRESHOLD


def filter_relevant_hits(
    hits: list[dict],
    *,
    min_threshold: float | None = None,
    relative_ratio: float | None = None,
) -> list[dict]:
    if not hits:
        return []

    threshold = min_threshold if min_threshold is not None else RAG_SIMILARITY_THRESHOLD
    ratio = relative_ratio if relative_ratio is not None else RAG_RELATIVE_SCORE_RATIO

    sorted_hits = sorted(hits, key=lambda item: item.get("similarity", 0), reverse=True)
    top_score = sorted_hits[0].get("similarity", 0)
    cutoff = max(threshold, top_score * ratio)

    return [hit for hit in sorted_hits if hit.get("similarity", 0) >= cutoff]
