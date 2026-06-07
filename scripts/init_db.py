#!/usr/bin/env python3
"""MariaDB 스키마 및 시드 데이터 초기화 스크립트."""

from pathlib import Path

import pymysql

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER


def run_sql_file(cursor, path: Path) -> None:
    sql_text = path.read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    for statement in statements:
        cursor.execute(statement)


def main() -> None:
    base = Path(__file__).resolve().parent.parent
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with conn.cursor() as cursor:
            run_sql_file(cursor, base / "db" / "schema.sql")
            run_sql_file(cursor, base / "db" / "seed.sql")
        print(f"Database '{DB_NAME}' initialized successfully.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
