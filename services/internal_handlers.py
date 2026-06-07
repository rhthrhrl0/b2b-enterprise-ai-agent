from db.connection import execute_query


def lookup_employee(keyword: str) -> dict:
    rows = execute_query(
        "SELECT id, username, name, email, department, role FROM users "
        "WHERE name LIKE %s OR username LIKE %s OR email LIKE %s LIMIT 5",
        (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"),
    )
    return {"count": len(rows), "employees": rows}


def department_headcount(department: str) -> dict:
    row = execute_query(
        "SELECT COUNT(*) AS headcount FROM users WHERE department LIKE %s",
        (f"%{department}%",),
        fetch="one",
    )
    return {"department": department, "headcount": row["headcount"] if row else 0}


def total_headcount() -> dict:
    row = execute_query("SELECT COUNT(*) AS headcount FROM users", fetch="one")
    return {"total_headcount": row["headcount"] if row else 0}


def all_department_headcount() -> dict:
    rows = execute_query(
        "SELECT department, COUNT(*) AS headcount FROM users "
        "GROUP BY department ORDER BY department"
    )
    total = sum(row["headcount"] for row in rows)
    return {"departments": rows, "total_headcount": total}


INTERNAL_HANDLERS = {
    "internal://employee_lookup": lookup_employee,
    "internal://department_headcount": department_headcount,
    "internal://total_headcount": total_headcount,
    "internal://all_department_headcount": all_department_headcount,
}


def call_internal_handler(endpoint_url: str, params: dict) -> dict:
    handler = INTERNAL_HANDLERS.get(endpoint_url)
    if not handler:
        raise ValueError(f"등록되지 않은 internal handler: {endpoint_url}")
    return handler(**params)
