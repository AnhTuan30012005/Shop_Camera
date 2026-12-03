"""Lớp kết nối PostgreSQL thuần sử dụng psycopg + ConnectionPool (không dùng ORM)."""

from contextlib import contextmanager
from pathlib import Path
from typing import Any

from flask import Flask, current_app
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

SCHEMA_PATH = Path(__file__).resolve().parent / "sql" / "schema.sql"


def init_db_pool(app: Flask) -> None:
    """Khởi tạo ConnectionPool PostgreSQL gắn vào app.extensions."""
    if app.config.get("SKIP_DB_POOL"):
        return

    dsn = app.config["DATABASE_URL"]
    pool = ConnectionPool(
        conninfo=dsn,
        min_size=0,
        max_size=5,
        timeout=25.0,
        max_idle=120.0,
        check=ConnectionPool.check_connection,
        kwargs={"row_factory": dict_row, "connect_timeout": 15},
        open=True,
    )
    app.extensions["db_pool"] = pool


def close_db_pool(app: Flask) -> None:
    """Đóng ConnectionPool an toàn khi tắt ứng dụng."""
    pool = app.extensions.pop("db_pool", None)
    if pool is not None:
        pool.close()


@contextmanager
def get_conn():
    """Context manager cấp phát kết nối và tự động commit/rollback."""
    pool = current_app.extensions.get("db_pool")
    if pool is None:
        raise RuntimeError(
            "PostgreSQL ConnectionPool chưa được khởi tạo. "
            "Hãy kiểm tra biến môi trường DATABASE_URL."
        )
    with pool.connection() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def fetch_all(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> list[dict[str, Any]]:
    """Thực thi SELECT trả về danh sách dictionary."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())


def fetch_one(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> dict[str, Any] | None:
    """Thực thi SELECT trả về 1 bản ghi dictionary hoặc None."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()


def execute_sql(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> Any:
    """Thực thi INSERT/UPDATE/DELETE; hỗ trợ RETURNING nếu có."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if cur.description is not None:
                return cur.fetchone()
            return cur.rowcount


def init_schema() -> None:
    """Đọc và thực thi schema.sql để tạo toàn bộ bảng trên PostgreSQL."""
    ddl = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(ddl)


def check_db_health() -> bool:
    """Kiểm tra tình trạng kết nối PostgreSQL qua SELECT 1."""
    row = fetch_one("SELECT 1 AS ok")
    return bool(row and row.get("ok") == 1)
