from db.connection import execute_query


def list_manual_inputs() -> list[dict]:
    return execute_query(
        "SELECT id, title, content, category, chroma_doc_id, created_at, updated_at "
        "FROM manual_manual_inputs ORDER BY id"
    )


def get_manual_input(manual_id: int) -> dict | None:
    return execute_query(
        "SELECT id, title, content, category, chroma_doc_id FROM manual_manual_inputs WHERE id = %s",
        (manual_id,),
        fetch="one",
    )


def create_manual_input(title: str, content: str, category: str = "general") -> int:
    return execute_query(
        "INSERT INTO manual_manual_inputs (title, content, category) VALUES (%s, %s, %s)",
        (title, content, category),
        fetch="none",
    )


def update_manual_input(
    manual_id: int,
    title: str,
    content: str,
    category: str,
    chroma_doc_id: str | None,
) -> None:
    execute_query(
        "UPDATE manual_manual_inputs SET title=%s, content=%s, category=%s, chroma_doc_id=%s "
        "WHERE id=%s",
        (title, content, category, chroma_doc_id, manual_id),
        fetch="none",
    )


def delete_manual_input(manual_id: int) -> dict | None:
    row = get_manual_input(manual_id)
    execute_query("DELETE FROM manual_manual_inputs WHERE id = %s", (manual_id,), fetch="none")
    return row


def set_chroma_doc_id(manual_id: int, chroma_doc_id: str) -> None:
    execute_query(
        "UPDATE manual_manual_inputs SET chroma_doc_id = %s WHERE id = %s",
        (chroma_doc_id, manual_id),
        fetch="none",
    )
