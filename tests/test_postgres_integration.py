"""Kiểm thử tích hợp trực tiếp trên PostgreSQL thật (chạy trong CI hoặc khi có TEST_DATABASE_URL)."""

import os

import pytest

from shop_camera import create_app
from shop_camera.config import TestingConfig
from shop_camera.db import fetch_one, init_schema
from shop_camera.seed import seed_database
from shop_camera.services.orders import create_order, transition_order_status
from shop_camera.services.warranty import lookup_warranties

TEST_DSN = os.environ.get("TEST_DATABASE_URL")


@pytest.mark.skipif(not TEST_DSN, reason="Bỏ qua kiểm thử Postgres live vì chưa đặt TEST_DATABASE_URL.")
def test_end_to_end_postgres_flow():
    class _LiveConfig(TestingConfig):
        DATABASE_URL = TEST_DSN

    app = create_app(_LiveConfig)
    with app.app_context():
        init_schema()
        seed_database()

        # 1. Lấy 1 máy cũ đang có serial (SN-A7M3-USED-01, stock=1)
        used_cam = fetch_one("SELECT id, stock FROM products WHERE sku = 'SN-A7M3-USED-01'")
        assert used_cam is not None
        assert used_cam["stock"] == 1

        # 2. Đặt mua qua transaction thật
        order = create_order(
            cart_quantities={used_cam["id"]: 1},
            customer_name="Khách Test CI",
            phone="0909111222",
            delivery_method="pickup",
            shipping_address="Test tại shop",
            payment_method="deposit_store",
        )
        assert order["status"] == "Chờ xác nhận"

        cam_after_order = fetch_one("SELECT stock FROM products WHERE id = %s", (used_cam["id"],))
        assert cam_after_order["stock"] == 0

        # 3. Hoàn tất đơn -> tự sinh bảo hành -> tra cứu thành công
        transition_order_status(order_id=order["id"], new_status="Đã giữ máy")
        transition_order_status(order_id=order["id"], new_status="Hoàn tất")
        warranties = lookup_warranties("0909111222")
        assert len(warranties) >= 1
        assert warranties[0]["effective_status"] == "active"

    # 4. Kiểm tra HTTP REST API kết nối DB thật
    client = app.test_client()
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/products?mount=Sony+E").status_code == 200
