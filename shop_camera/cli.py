"""Điểm khởi chạy CLI khi đóng gói thành package shop-camera."""

import argparse

from shop_camera import create_app
from shop_camera.db import init_schema
from shop_camera.seed import seed_database


def main() -> None:
    """Chạy server web hoặc khởi tạo cơ sở dữ liệu PostgreSQL."""
    parser = argparse.ArgumentParser(description="Shop_Camera CLI")
    parser.add_argument(
        "command",
        nargs="?",
        default="run",
        choices=["run", "init-db"],
        help="run: chạy web server; init-db: tạo bảng & nạp dữ liệu mẫu",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    app = create_app()
    if args.command == "init-db":
        with app.app_context():
            init_schema()
            print(seed_database())
    else:
        app.run(host=args.host, port=args.port)
