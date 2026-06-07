from contextlib import contextmanager
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER


@contextmanager
def get_connection(database: str | None = None):
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=database or DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute_query(
    sql: str,
    params: tuple | dict | None = None,
    *,
    fetch: str = "all",
    database: str | None = None,
) -> Any:
    with get_connection(database) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            if fetch == "none":
                return cursor.lastrowid
            if fetch == "one":
                return cursor.fetchone()
            return cursor.fetchall()
