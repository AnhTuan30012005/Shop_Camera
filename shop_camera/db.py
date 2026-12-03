"""Lớp kết nối PostgreSQL thuần sử dụng psycopg + ResilientConnectionPool (không ORM)."""

import queue
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from flask import Flask, current_app
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row

SCHEMA_PATH = Path(__file__).resolve().parent / "sql" / "schema.sql"


class ResilientConnectionPool:
    """Pool kết nối đồng bộ dùng LifoQueue + BoundedSemaphore, không dùng thread nền."""

    def __init__(
        self,
        conninfo: str,
        *,
        max_size: int = 8,
        timeout: float = 15.0,
        max_idle: float = 90.0,
        max_lifetime: float = 240.0,
        ping_after_idle: float = 5.0,
        kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.conninfo = conninfo
        self.max_size = max_size
        self.timeout = timeout
        self.max_idle = max_idle
        self.max_lifetime = max_lifetime
        self.ping_after_idle = ping_after_idle
        self.kwargs = dict(kwargs or {})

        self._pool: queue.LifoQueue[tuple[psycopg.Connection[Any], float, float]] = queue.LifoQueue(
            maxsize=max_size
        )
        self._sem = threading.BoundedSemaphore(max_size)
        self._closed = False
        self._lock = threading.Lock()
        self._connections_num = 0

    @staticmethod
    def _close_quietly(conn: psycopg.Connection[Any]) -> None:
        try:
            conn.close()
        except Exception:
            pass

    def _is_healthy(self, conn: psycopg.Connection[Any], created_at: float, last_used: float) -> bool:
        if conn.closed or conn.broken:
            return False
        now = time.monotonic()
        if (now - created_at) > self.max_lifetime or (now - last_used) > self.max_idle:
            return False
        if conn.pgconn.transaction_status != TransactionStatus.IDLE:
            return False
        if (now - last_used) <= self.ping_after_idle:
            return True

        was_autocommit = conn.autocommit
        try:
            conn.autocommit = True
            conn.execute("")
            conn.autocommit = was_autocommit
            return True
        except Exception:
            return False

    def _open_fresh_connection(self) -> tuple[psycopg.Connection[Any], float]:
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                conn = psycopg.connect(self.conninfo, **self.kwargs)
                with self._lock:
                    self._connections_num += 1
                return conn, time.monotonic()
            except psycopg.OperationalError as exc:
                last_exc = exc
                if attempt == 0:
                    time.sleep(0.4)
        assert last_exc is not None
        raise last_exc

    def _acquire_conn(self) -> tuple[psycopg.Connection[Any], float]:
        while True:
            try:
                conn, created_at, last_used = self._pool.get_nowait()
            except queue.Empty:
                break
            if self._is_healthy(conn, created_at, last_used):
                return conn, created_at
            self._close_quietly(conn)

        return self._open_fresh_connection()

    def _release_conn(self, conn: psycopg.Connection[Any], created_at: float) -> None:
        now = time.monotonic()
        if (
            self._closed
            or conn.closed
            or conn.broken
            or (now - created_at) > self.max_lifetime
            or conn.pgconn.transaction_status != TransactionStatus.IDLE
        ):
            self._close_quietly(conn)
            return

        try:
            self._pool.put_nowait((conn, created_at, now))
        except queue.Full:
            self._close_quietly(conn)

    @contextmanager
    def connection(self, timeout: float | None = None):
        """Cấp phát kết nối khỏe mạnh với giới hạn đồng thời an toàn."""
        if self._closed:
            raise RuntimeError("ConnectionPool đã đóng.")
        wait_timeout = self.timeout if timeout is None else timeout
        if not self._sem.acquire(timeout=wait_timeout):
            raise TimeoutError(f"Hết thời gian chờ slot PostgreSQL sau {wait_timeout:.1f}s.")
        conn: psycopg.Connection[Any] | None = None
        created_at = time.monotonic()
        try:
            conn, created_at = self._acquire_conn()
            yield conn
        finally:
            if conn is not None:
                self._release_conn(conn, created_at)
            self._sem.release()

    def get_stats(self) -> dict[str, int]:
        """Thống kê nhanh trạng thái pool phục vụ kiểm tra vận hành."""
        return {
            "pool_max": self.max_size,
            "pool_available": self._pool.qsize(),
            "connections_num": self._connections_num,
        }

    def close(self) -> None:
        """Đóng toàn bộ kết nối đang nhàn rỗi trong pool."""
        self._closed = True
        while True:
            try:
                conn, _, _ = self._pool.get_nowait()
            except queue.Empty:
                break
            self._close_quietly(conn)


def init_db_pool(app: Flask) -> None:
    """Khởi tạo ResilientConnectionPool PostgreSQL gắn vào app.extensions."""
    if app.config.get("SKIP_DB_POOL"):
        return

    dsn = app.config["DATABASE_URL"]
    pool = ResilientConnectionPool(
        conninfo=dsn,
        max_size=8,
        timeout=15.0,
        max_idle=90.0,
        max_lifetime=240.0,
        ping_after_idle=5.0,
        kwargs={
            "row_factory": dict_row,
            "connect_timeout": 10,
            "tcp_user_timeout": 8000,
            "keepalives": 1,
            "keepalives_idle": 20,
            "keepalives_interval": 5,
            "keepalives_count": 2,
            "prepare_threshold": None,
        },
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
            if not conn.closed:
                try:
                    conn.rollback()
                except psycopg.Error:
                    pass
            raise


def _run_select(
    sql: str,
    params: tuple[Any, ...] | dict[str, Any],
    *,
    fetch_many: bool,
) -> Any:
    """Thực thi truy vấn đọc với 1 lần thử lại khi kết nối pool rớt bất chợt."""
    for attempt in range(2):
        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(sql, params)
                    return list(cur.fetchall()) if fetch_many else cur.fetchone()
        except (psycopg.OperationalError, psycopg.InterfaceError):
            if attempt == 1:
                raise


def fetch_all(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> list[dict[str, Any]]:
    """Thực thi SELECT trả về danh sách dictionary."""
    return list(_run_select(sql, params, fetch_many=True))


def fetch_one(sql: str, params: tuple[Any, ...] | dict[str, Any] = ()) -> dict[str, Any] | None:
    """Thực thi SELECT trả về 1 bản ghi dictionary hoặc None."""
    return _run_select(sql, params, fetch_many=False)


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
