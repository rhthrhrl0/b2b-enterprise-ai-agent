import json

from db.connection import execute_query


def list_data_services(*, active_only: bool = False) -> list[dict]:
    sql = (
        "SELECT id, name, description, endpoint_url, http_method, parameters_schema, "
        "is_active, created_at, updated_at FROM data_services"
    )
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id"
    rows = execute_query(sql)
    for row in rows:
        schema = row.get("parameters_schema")
        if isinstance(schema, str):
            row["parameters_schema"] = json.loads(schema)
    return rows


def get_data_service(service_id: int) -> dict | None:
    row = execute_query(
        "SELECT id, name, description, endpoint_url, http_method, parameters_schema, is_active "
        "FROM data_services WHERE id = %s",
        (service_id,),
        fetch="one",
    )
    if row and isinstance(row.get("parameters_schema"), str):
        row["parameters_schema"] = json.loads(row["parameters_schema"])
    return row


def create_data_service(
    name: str,
    description: str,
    endpoint_url: str,
    http_method: str,
    parameters_schema: dict,
    is_active: bool = True,
) -> int:
    return execute_query(
        "INSERT INTO data_services (name, description, endpoint_url, http_method, "
        "parameters_schema, is_active) VALUES (%s, %s, %s, %s, %s, %s)",
        (
            name,
            description,
            endpoint_url,
            http_method.upper(),
            json.dumps(parameters_schema, ensure_ascii=False),
            int(is_active),
        ),
        fetch="none",
    )


def update_data_service(
    service_id: int,
    name: str,
    description: str,
    endpoint_url: str,
    http_method: str,
    parameters_schema: dict,
    is_active: bool,
) -> None:
    execute_query(
        "UPDATE data_services SET name=%s, description=%s, endpoint_url=%s, http_method=%s, "
        "parameters_schema=%s, is_active=%s WHERE id=%s",
        (
            name,
            description,
            endpoint_url,
            http_method.upper(),
            json.dumps(parameters_schema, ensure_ascii=False),
            int(is_active),
            service_id,
        ),
        fetch="none",
    )


def delete_data_service(service_id: int) -> None:
    execute_query("DELETE FROM data_services WHERE id = %s", (service_id,), fetch="none")
