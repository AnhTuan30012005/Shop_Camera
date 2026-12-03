"""Kiểm thử Schema PostgreSQL v2.0 (17 bảng) và các ràng buộc toàn vẹn nghiệp vụ UC-01..UC-09."""

import os
from pathlib import Path

import psycopg
import pytest
from psycopg.rows import dict_row

from shop_camera.seed_v2 import seed_v2_with_cursor

SCHEMA_V2_PATH = Path(__file__).resolve().parent.parent / "shop_camera" / "sql" / "schema_v2.sql"
PG_DSN = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")


def test_schema_v2_ddl_has_all_17_tables():
    """Kiểm tra tĩnh DDL schema_v2.sql khai báo đủ 17 bảng và các CHECK ràng buộc cốt lõi."""
    ddl = SCHEMA_V2_PATH.read_text(encoding="utf-8")
    expected_tables = [
        "users",
        "categories",
        "brands",
        "camera_mounts",
        "gift_boxes",
        "products",
        "product_variants",
        "gift_box_items",
        "product_images",
        "customers",
        "inventory_units",
        "orders",
        "order_items",
        "order_status_history",
        "payment_transactions",
        "service_tickets",
        "trade_in_requests",
    ]
    for tbl in expected_tables:
        assert f"CREATE TABLE IF NOT EXISTS {tbl}" in ddl

    assert "chk_gift_physical_requires_variant" in ddl
    assert "chk_gift_zero_price" in ddl


@pytest.mark.skipif(not PG_DSN, reason="Bỏ qua kiểm thử DDL v2 trên Postgres live vì chưa có TEST_DATABASE_URL / DATABASE_URL.")
def test_schema_v2_and_seed_on_isolated_postgres_schema():
    """Chạy trực tiếp schema_v2.sql & seed_v2 trên schema v2_test biệt lập (không ảnh hưởng public.*)."""
    ddl = SCHEMA_V2_PATH.read_text(encoding="utf-8")
    schema_name = "v2_test"

    with psycopg.connect(PG_DSN, row_factory=dict_row, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE")
            cur.execute(f"CREATE SCHEMA {schema_name}")
            cur.execute(f"SET search_path TO {schema_name}")

            # 1. Thực thi toàn bộ 17 bảng từ schema_v2.sql
            cur.execute(ddl)

            # 2. Nạp dữ liệu mẫu v2
            summary = seed_v2_with_cursor(cur)
            assert summary["categories"] >= 13
            assert summary["brands"] >= 10
            assert summary["mounts"] >= 6

            # 3. Kiểm tra 17 bảng đều được tạo đúng trong schema v2_test
            cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = %s
                """,
                (schema_name,),
            )
            created_tables = {r["table_name"] for r in cur.fetchall()}
            assert len(created_tables) == 17

            # 4. Kiểm tra biến thể đa ngàm của Sigma có 2 giá khác nhau
            cur.execute(
                """
                SELECT cm.code, pv.price
                FROM product_variants pv
                JOIN camera_mounts cm ON cm.id = pv.mount_id
                WHERE pv.sku IN ('SG-2470II-E', 'SG-2470II-L')
                ORDER BY pv.price DESC
                """
            )
            sigma_rows = cur.fetchall()
            assert [(r["code"], r["price"]) for r in sigma_rows] == [
                ("sony-e", 29_900_000),
                ("l-mount", 28_900_000),
            ]

            # 5. Kiểm tra ràng buộc CHECK: quà tặng is_gift=TRUE bắt buộc unit_price = 0 (BR-02)
            cur.execute("SELECT id FROM orders WHERE order_code = 'CAM-V2-0001'")
            ord_id = cur.fetchone()["id"]
            cur.execute("SELECT id FROM product_variants WHERE sku = 'ACC-GIFT-CHONGAM'")
            gift_vid = cur.fetchone()["id"]

            cur.execute("SAVEPOINT sp_gift_check")
            with pytest.raises(psycopg.errors.CheckViolation):
                cur.execute(
                    """
                    INSERT INTO order_items (
                        order_id, variant_id, product_name_snapshot,
                        variant_label_snapshot, unit_price, quantity, is_gift
                    ) VALUES (%s, %s, 'Gift', 'Gift', 50000, 1, TRUE)
                    """,
                    (ord_id, gift_vid),
                )
            cur.execute("ROLLBACK TO SAVEPOINT sp_gift_check")

            # 6. Kiểm tra RMA & Trade-In đã có dữ liệu hợp lệ
            cur.execute("SELECT ticket_type, status FROM service_tickets WHERE ticket_code = 'RMA-2026-0001'")
            rma = cur.fetchone()
            assert rma["ticket_type"] == "free_cleaning_focus"

            cur.execute("SELECT bought_at_shop, deduction_rate, offered_price FROM trade_in_requests WHERE request_code = 'TI-2026-0001'")
            ti = cur.fetchone()
            assert ti["bought_at_shop"] is True
            assert float(ti["deduction_rate"]) == 0.15
            assert ti["offered_price"] == 15_300_000

        conn.rollback()  # Thu hồi toàn bộ v2_test schema sau khi xác nhận pass sạch sẽ
