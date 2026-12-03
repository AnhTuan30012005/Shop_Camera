"""Điểm khởi chạy ứng dụng Shop_Camera cho local development và Gunicorn production."""

import os

from shop_camera import create_app
from shop_camera.db import fetch_one, init_schema
from shop_camera.seed import seed_database

app = create_app()


def ensure_initialized() -> None:
    """Khởi tạo/nâng cấp schema & dữ liệu mẫu an toàn khi chạy ứng dụng."""
    with app.app_context():
        exists = fetch_one("SELECT to_regclass('public.warranty_service_tickets') AS tbl")
        if exists and exists.get("tbl"):
            return
        init_schema()
        seed_database()


if os.environ.get("AUTO_INIT_DB", "1") == "1":
    try:
        ensure_initialized()
    except Exception as exc:
        # Cho phép app khởi động để hiển thị hướng dẫn nếu DB chưa sẵn sàng
        print(f"[Cảnh báo khởi tạo DB]: {exc}")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
