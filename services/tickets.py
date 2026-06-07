from db.connection import execute_query


def list_tickets(*, status: str | None = None, assignee_id: int | None = None) -> list[dict]:
    sql = (
        "SELECT t.id, t.title, t.question, t.assignee_id, t.status, t.answer, "
        "t.created_by, t.rag_synced, t.created_at, t.updated_at, "
        "u.name AS assignee_name, c.name AS creator_name "
        "FROM tickets t "
        "LEFT JOIN users u ON t.assignee_id = u.id "
        "LEFT JOIN users c ON t.created_by = c.id "
        "WHERE 1=1"
    )
    params: list = []
    if status:
        sql += " AND t.status = %s"
        params.append(status)
    if assignee_id is not None:
        sql += " AND t.assignee_id = %s"
        params.append(assignee_id)
    sql += " ORDER BY t.updated_at DESC, t.id DESC"
    return execute_query(sql, tuple(params) if params else None)


def get_ticket(ticket_id: int) -> dict | None:
    return execute_query(
        "SELECT t.*, u.name AS assignee_name FROM tickets t "
        "LEFT JOIN users u ON t.assignee_id = u.id WHERE t.id = %s",
        (ticket_id,),
        fetch="one",
    )


def create_ticket(
    title: str,
    question: str,
    assignee_id: int,
    created_by: int | None = None,
) -> int:
    return execute_query(
        "INSERT INTO tickets (title, question, assignee_id, status, created_by) "
        "VALUES (%s, %s, %s, 'OPEN', %s)",
        (title, question, assignee_id, created_by),
        fetch="none",
    )


def transfer_ticket(ticket_id: int, new_assignee_id: int) -> None:
    execute_query(
        "UPDATE tickets SET assignee_id = %s, status = 'IN_PROGRESS' WHERE id = %s",
        (new_assignee_id, ticket_id),
        fetch="none",
    )


def resolve_ticket(ticket_id: int, answer: str) -> None:
    execute_query(
        "UPDATE tickets SET answer = %s, status = 'RESOLVED' WHERE id = %s",
        (answer, ticket_id),
        fetch="none",
    )


def mark_ticket_rag_synced(ticket_id: int) -> None:
    execute_query(
        "UPDATE tickets SET rag_synced = 1 WHERE id = %s",
        (ticket_id,),
        fetch="none",
    )


def list_resolved_not_synced() -> list[dict]:
    return list_tickets(status="RESOLVED")


def pick_default_assignee() -> int | None:
    row = execute_query(
        "SELECT id FROM users WHERE role IN ('agent', 'admin') ORDER BY id LIMIT 1",
        fetch="one",
    )
    return row["id"] if row else None
