"""Application Factory cho hệ thống Shop_Camera."""

import atexit

from flask import Flask, jsonify, render_template, request, session

from shop_camera.config import Config
from shop_camera.db import close_db_pool, fetch_one, init_db_pool, init_schema
from shop_camera.routes.admin import admin_bp
from shop_camera.routes.api import api_bp
from shop_camera.routes.shop import shop_bp
from shop_camera.seed import seed_database


def create_app(config_class: type[Config] = Config, skip_db_init: bool = False) -> Flask:
    """Khởi tạo và cấu hình ứng dụng Flask Shop_Camera."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    if skip_db_init:
        app.config["SKIP_DB_POOL"] = True

    init_db_pool(app)
    atexit.register(close_db_pool, app)

    @app.template_filter("vnd")
    def vnd_filter(value) -> str:
        try:
            return f"{int(value or 0):,}".replace(",", ".") + " đ"
        except (ValueError, TypeError):
            return "0 đ"

    @app.context_processor
    def inject_globals():
        cart = session.get("cart", {})
        cart_count = sum(int(q) for q in cart.values()) if isinstance(cart, dict) else 0
        compare_count = len(session.get("compare", []))

        pending_orders_count = 0
        if not app.config.get("SKIP_DB_POOL") and request.path.startswith("/admin"):
            try:
                row = fetch_one(
                    "SELECT COUNT(*) AS cnt FROM orders WHERE status = 'Chờ xác nhận'"
                )
                pending_orders_count = int(row["cnt"]) if row else 0
            except Exception:
                pending_orders_count = 0

        return {
            "cart_count": cart_count,
            "compare_count": compare_count,
            "pending_orders_count": pending_orders_count,
            "admin_user": session.get("admin_user"),
        }

    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(404)
    def handle_404(error):
        msg = getattr(error, "description", "Không tìm thấy tài nguyên yêu cầu.")
        if request.path.startswith("/api/"):
            return jsonify({"error": msg}), 404
        return render_template("error.html", code=404, message=msg), 404

    @app.errorhandler(500)
    def handle_500(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Lỗi máy chủ nội bộ."}), 500
        return render_template(
            "error.html",
            code=500,
            message="Hệ thống gặp sự cố kết nối hoặc xử lý dữ liệu. Vui lòng thử lại sau.",
        ), 500

    @app.cli.command("init-db")
    def cli_init_db():
        """Khởi tạo bảng PostgreSQL và nạp dữ liệu mẫu."""
        init_schema()
        msg = seed_database()
        print(msg)

    return app
