"""Cấu hình ứng dụng Shop_Camera nạp từ biến môi trường / tệp .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Cấu hình mặc định cho môi trường phát triển và production."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "shop-camera-dev-secret-key-2026")
    DATABASE_URL = os.environ.get(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/shop_camera",
    )

    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@123")
    ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY", "shop-camera-dev-api-key")

    UPLOAD_FOLDER = str(Path(__file__).resolve().parent / "static" / "uploads")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Nghiệp vụ vận chuyển & đặt cọc máy ảnh giá trị cao
    FREE_SHIP_THRESHOLD = 5_000_000
    INSURED_SHIPPING_FEE = 35_000
    DEPOSIT_THRESHOLD = 15_000_000
    DEPOSIT_RATE = 0.10


class TestingConfig(Config):
    """Cấu hình cho môi trường kiểm thử tự động."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    DATABASE_URL = os.environ.get(
        "TEST_DATABASE_URL",
        os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/shop_camera_test"),
    )
    ADMIN_API_KEY = "test-api-key"
