from db.connection import execute_query


def get_all_users() -> list[dict]:
    return execute_query(
        "SELECT id, username, name, email, department, role FROM users ORDER BY id"
    )


def get_agents() -> list[dict]:
    return execute_query(
        "SELECT id, username, name, email, department, role FROM users "
        "WHERE role IN ('agent', 'admin') ORDER BY id"
    )


def get_user_by_id(user_id: int) -> dict | None:
    return execute_query(
        "SELECT id, username, name, email, department, role FROM users WHERE id = %s",
        (user_id,),
        fetch="one",
    )
