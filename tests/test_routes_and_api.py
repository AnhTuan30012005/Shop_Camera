"""Kiểm thử toàn diện Flask Routes (Storefront & Admin) và REST API v1."""

import pytest

from shop_camera import create_app
from shop_camera.config import TestingConfig
from shop_camera.routes import admin as admin_routes
from shop_camera.routes import api as api_routes
from shop_camera.routes import shop as shop_routes
from shop_camera.services.admin import AdminBusinessError
from shop_camera.services.orders import OrderError
from shop_camera.services.sepay import SepayError

SAMPLE_PRODUCT = {
    "id": 1,
    "sku": "SN-A7M4-NEW",
    "name": "Sony Alpha A7 IV Body",
    "slug": "sony-alpha-a7-iv",
    "brand_id": 1,
    "category_id": 1,
    "brand_name": "Sony",
    "brand_slug": "sony",
    "category_name": "Body Máy Ảnh",
    "category_slug": "body",
    "product_type": "body",
    "condition": "new",
    "condition_percent": 100,
    "mount_type": "Sony E",
    "price": 52_900_000,
    "original_price": 56_900_000,
    "stock": 3,
    "warranty_months": 24,
    "specs": {"sensor": "33MP Full-Frame"},
    "description": "Body Full-Frame đa dụng",
    "image_filename": "",
    "is_active": True,
}


@pytest.fixture
def client():
    app = create_app(TestingConfig, skip_db_init=True)
    return app.test_client()


def _patch_catalog(monkeypatch):
    monkeypatch.setattr(
        shop_routes,
        "search_products",
        lambda **kw: {
            "items": [SAMPLE_PRODUCT],
            "total": 1,
            "page": 1,
            "per_page": 12,
            "total_pages": 1,
            "has_prev": False,
            "has_next": False,
        },
    )
    monkeypatch.setattr(shop_routes, "list_categories", lambda: [{"id": 1, "name": "Body", "slug": "body"}])
    monkeypatch.setattr(shop_routes, "list_brands", lambda: [{"id": 1, "name": "Sony", "slug": "sony"}])
    monkeypatch.setattr(shop_routes, "list_mount_types", lambda: ["Sony E"])
    monkeypatch.setattr(
        shop_routes,
        "get_recent_reviews",
        lambda limit=4: [
            {
                "id": 1,
                "product_id": 1,
                "reviewer_name": "Hoàng Gia Huy",
                "rating": 5,
                "comment": "Máy chuẩn chính hãng, kiểm tra shot tận quầy rất an tâm.",
                "product_name": "Sony Alpha A7 IV Body",
                "image_filename": "",
                "price": 51990000,
                "is_contact_only": False,
                "brand_name": "Sony",
            }
        ],
    )


def test_storefront_catalog_detail_compare(client, monkeypatch):
    _patch_catalog(monkeypatch)
    monkeypatch.setattr(
        shop_routes,
        "get_product_detail",
        lambda pid: {
            "product": SAMPLE_PRODUCT,
            "units": [{"id": 1, "serial_number": "SN-101", "shutter_count": 0, "cosmetic_note": "Mới"}],
            "images": [],
            "compatible": [],
        }
        if pid == 1
        else None,
    )
    monkeypatch.setattr(
        shop_routes,
        "get_compare_products",
        lambda ids: {"products": [SAMPLE_PRODUCT] if 1 in ids else [], "spec_keys": ["sensor"]},
    )

    res = client.get("/products?mount=Sony+E&condition=new&price_range=over_30m")
    assert res.status_code == 200
    html = res.get_data(as_text=True)
    assert "Sony Alpha A7 IV Body" in html
    assert "row-cols-2" in html
    assert 'id="mobileNavDrawer"' in html
    assert 'id="mobileFilterDrawer"' in html
    assert "<span>Admin</span>" not in html
    assert "Đăng nhập Admin" not in html
    assert "retail-trust-bar" not in html
    assert "Đánh giá thực tế từ khách hàng" in html
    assert "catalog-filter-toolbar" in html
    assert "card-cta-outline" in html
    assert "retail-service-card" not in html
    assert 'id="theme-toggle-btn"' in html
    assert '<meta name="color-scheme" content="light dark">' in html

    res_detail = client.get("/products/1")
    assert res_detail.status_code == 200
    assert "33MP Full-Frame" in res_detail.get_data(as_text=True)

    res_404 = client.get("/products/999")
    assert res_404.status_code == 404

    res_cmp_add = client.post("/compare/toggle/1", follow_redirects=True)
    assert res_cmp_add.status_code == 200
    assert "33MP Full-Frame" in res_cmp_add.get_data(as_text=True)


def test_cart_checkout_and_warranty_flow(client, monkeypatch):
    _patch_catalog(monkeypatch)
    monkeypatch.setattr(
        shop_routes,
        "get_product_detail",
        lambda pid: {"product": SAMPLE_PRODUCT, "units": [], "images": [], "compatible": []},
    )
    monkeypatch.setattr(
        shop_routes,
        "get_cart_details",
        lambda raw, **kw: {
            "items": [
                {
                    "product": SAMPLE_PRODUCT,
                    "quantity": int(raw.get("1", 1)),
                    "unit_price": 52_900_000,
                    "line_total": 52_900_000,
                    "is_max": False,
                    "adjusted": False,
                }
            ]
            if raw
            else [],
            "updated_session_cart": raw,
            "subtotal": 52_900_000 if raw else 0,
            "shipping_fee": 0,
            "deposit_amount": 5_290_000 if raw else 0,
            "grand_total": 52_900_000 if raw else 0,
            "total_qty": 1 if raw else 0,
            "mount_warnings": [],
        },
    )
    monkeypatch.setattr(
        shop_routes,
        "create_order",
        lambda **kw: {"id": 10, "order_code": "CAM-2026-XYZ", "status": "Chờ xác nhận"},
    )
    monkeypatch.setattr(
        shop_routes,
        "get_order_detail",
        lambda **kw: {
            "order": {
                "id": 10,
                "order_code": "CAM-2026-XYZ",
                "customer_name": "Nguyễn An",
                "phone": "0912345678",
                "delivery_method": "pickup",
                "shipping_address": "Tại shop",
                "shipping_fee": 0,
                "total_amount": 52_900_000,
                "status": "Chờ xác nhận",
            },
            "items": [
                {
                    "product_name_snapshot": "Sony Alpha A7 IV Body",
                    "serial_snapshot": "SN-101",
                    "unit_price": 52_900_000,
                    "quantity": 1,
                }
            ],
            "history": [],
            "warranties": [],
            "allowed_next": [],
        },
    )
    monkeypatch.setattr(
        shop_routes,
        "lookup_warranties",
        lambda q: [
            {
                "warranty_code": "BH-2026-0001",
                "product_name": "Sony Alpha A7 IV Body",
                "serial_number": "SN-101",
                "customer_name": "Nguyễn An",
                "customer_phone": "0912345678",
                "start_date": "2026-12-03",
                "end_date": "2028-12-03",
                "order_code": "CAM-2026-XYZ",
                "effective_status": "active",
                "remaining_days": 730,
            }
        ],
    )
    monkeypatch.setattr(shop_routes, "lookup_service_tickets", lambda q: [])

    res_add = client.post("/cart/add/1", data={"quantity": 1}, follow_redirects=True)
    assert res_add.status_code == 200

    res_cart = client.get("/cart")
    assert res_cart.status_code == 200
    assert "Sony Alpha A7 IV Body" in res_cart.get_data(as_text=True)

    # Tăng/giảm số lượng và GET checkout
    assert client.post("/cart/update/1/increase", follow_redirects=True).status_code == 200
    assert client.post("/cart/update/1/decrease", follow_redirects=True).status_code == 200
    assert client.get("/checkout").status_code == 200

    # Checkout hợp lệ
    res_co = client.post(
        "/checkout",
        data={
            "customer_name": "Nguyễn An",
            "phone": "0912345678",
            "email": "an@example.com",
            "delivery_method": "pickup",
            "shipping_address": "77 Nguyễn Huệ, Huế",
            "payment_method": "deposit_store",
            "note": "Test máy",
        },
        follow_redirects=True,
    )
    assert res_co.status_code == 200
    assert "CAM-2026-XYZ" in res_co.get_data(as_text=True)

    assert client.post("/cart/clear", follow_redirects=True).status_code == 200

    res_w = client.get("/warranty?q=BH-2026-0001")
    assert res_w.status_code == 200
    assert "Còn bảo hành" in res_w.get_data(as_text=True)


def test_admin_portal_auth_and_flows(client, monkeypatch):
    _patch_catalog(monkeypatch)
    res_unauth = client.get("/admin/dashboard")
    assert res_unauth.status_code == 302
    assert "/admin/login" in res_unauth.headers["Location"]

    monkeypatch.setattr(
        admin_routes,
        "verify_admin_credentials",
        lambda u, p: {"id": 1, "username": "admin", "full_name": "Admin", "role": "admin"}
        if u == "admin" and p == "pass"
        else None,
    )
    monkeypatch.setattr(
        admin_routes,
        "get_dashboard_metrics",
        lambda: {
            "stats": {"total_products": 10, "pending_orders": 2, "monthly_revenue": 52_900_000, "low_stock_count": 3},
            "low_stock_products": [],
            "recent_orders": [],
            "daily_labels": ["01/12", "02/12"],
            "daily_revenue": [0, 52_900_000],
        },
    )
    monkeypatch.setattr(
        admin_routes,
        "search_products",
        lambda **kw: {"items": [SAMPLE_PRODUCT], "total": 1, "page": 1, "total_pages": 1},
    )
    monkeypatch.setattr(admin_routes, "list_brands", lambda: [{"id": 1, "name": "Sony", "slug": "sony", "country": "Nhật", "product_count": 1}])
    monkeypatch.setattr(admin_routes, "list_categories", lambda: [{"id": 1, "name": "Body", "slug": "body", "description": "", "product_count": 1}])
    monkeypatch.setattr(admin_routes, "get_product_detail", lambda pid: {"product": SAMPLE_PRODUCT, "units": []})
    monkeypatch.setattr(admin_routes, "save_uploaded_image", lambda f: "")
    monkeypatch.setattr(admin_routes, "create_product", lambda data: 12)
    monkeypatch.setattr(admin_routes, "create_brand", lambda *a, **kw: 2)
    monkeypatch.setattr(admin_routes, "create_category", lambda *a, **kw: 2)
    monkeypatch.setattr(
        admin_routes,
        "list_orders",
        lambda **kw: {
            "items": [],
            "status_counts": {},
            "total_all": 0,
            "filtered_count": 0,
            "filtered_value": 0,
            "page": 1,
            "total_pages": 1,
        },
    )
    monkeypatch.setattr(
        admin_routes,
        "get_order_detail",
        lambda **kw: {
            "order": {
                "id": 10,
                "order_code": "CAM-10",
                "customer_name": "An",
                "phone": "0912345678",
                "shipping_address": "Huế",
                "total_amount": 1000000,
                "status": "Chờ xác nhận",
            },
            "items": [],
            "history": [],
            "warranties": [],
            "allowed_next": ["Đã giữ máy", "Đã huỷ"],
        },
    )
    monkeypatch.setattr(admin_routes, "transition_order_status", lambda **kw: {"id": 10, "status": "Đã giữ máy"})

    # Login sai
    assert "không chính xác" in client.post("/admin/login", data={"username": "admin", "password": "bad"}).get_data(as_text=True)

    # Login đúng
    res_login = client.post("/admin/login", data={"username": "admin", "password": "pass"}, follow_redirects=True)
    assert res_login.status_code == 200
    assert "Tổng quan Cửa hàng Máy ảnh" in res_login.get_data(as_text=True)

    # Các màn hình quản trị
    assert client.get("/admin/products").status_code == 200
    assert client.get("/admin/products/new").status_code == 200
    assert client.get("/admin/products/1/edit").status_code == 200
    assert client.post(
        "/admin/products/new",
        data={
            "sku": "TST-01",
            "name": "Sony A7C",
            "brand_id": 1,
            "category_id": 1,
            "product_type": "body",
            "condition": "new",
            "condition_percent": 100,
            "mount_type": "Sony E",
            "price": 35_000_000,
            "stock": 2,
            "warranty_months": 24,
        },
        follow_redirects=True,
    ).status_code == 200
    assert client.get("/admin/brands").status_code == 200
    assert client.post("/admin/brands", data={"name": "Nikon", "country": "Nhật"}, follow_redirects=True).status_code == 200
    assert client.get("/admin/categories").status_code == 200
    assert client.post("/admin/categories", data={"name": "Đèn Flash"}, follow_redirects=True).status_code == 200
    assert client.get("/admin/orders").status_code == 200
    assert client.get("/admin/orders/10").status_code == 200
    assert client.post("/admin/orders/10", data={"new_status": "Đã giữ máy"}, follow_redirects=True).status_code == 200
    assert client.post("/admin/logout", follow_redirects=True).status_code == 200


def test_rest_api_v1_endpoints(client, monkeypatch):
    monkeypatch.setattr(api_routes, "check_db_health", lambda: True)
    monkeypatch.setattr(api_routes, "list_brands", lambda: [{"id": 1, "name": "Sony"}])
    monkeypatch.setattr(api_routes, "list_categories", lambda: [{"id": 1, "name": "Body"}])
    monkeypatch.setattr(api_routes, "search_products", lambda **kw: {"items": [SAMPLE_PRODUCT], "total": 1})
    monkeypatch.setattr(api_routes, "get_product_detail", lambda pid: {"product": SAMPLE_PRODUCT} if pid == 1 else None)
    monkeypatch.setattr(api_routes, "get_compare_products", lambda ids: {"products": [SAMPLE_PRODUCT], "spec_keys": []})
    monkeypatch.setattr(api_routes, "create_product", lambda payload: 99)
    monkeypatch.setattr(api_routes, "update_product", lambda pid, payload: None)
    monkeypatch.setattr(api_routes, "lookup_warranties", lambda q: [{"warranty_code": "BH-1"}])
    monkeypatch.setattr(api_routes, "lookup_service_tickets", lambda q: [{"ticket_code": "RMA-1"}])
    monkeypatch.setattr(
        api_routes,
        "create_order",
        lambda **kw: {"id": 7, "order_code": "CAM-API-7", "status": "Chờ xác nhận"},
    )
    monkeypatch.setattr(
        api_routes,
        "get_order_detail",
        lambda **kw: {"order": {"order_code": "CAM-API-7"}} if kw.get("order_code") == "CAM-API-7" else None,
    )
    monkeypatch.setattr(
        api_routes,
        "transition_order_status",
        lambda **kw: {"id": 7, "status": kw["new_status"]},
    )

    res_livez = client.get("/healthz")
    assert res_livez.status_code == 200
    assert res_livez.get_json() == {"status": "ok"}

    assert client.get("/api/v1/health").get_json()["database"] == "connected"
    assert client.get("/api/v1/brands").status_code == 200
    assert client.get("/api/v1/categories").status_code == 200
    assert client.get("/api/v1/products").get_json()["total"] == 1
    assert client.get("/api/v1/products/1").status_code == 200
    assert client.get("/api/v1/products/999").status_code == 404
    assert client.get("/api/v1/compare?ids=1").status_code == 200
    assert client.get("/api/v1/orders/CAM-API-7").status_code == 200
    assert client.get("/api/v1/orders/NOPE").status_code == 404
    assert client.get("/api/v1/warranties/lookup?q=BH-1").status_code == 200
    assert client.get("/api/v1/warranties/lookup").status_code == 400
    assert client.get("/api/v1/openapi.json").status_code == 200
    assert client.get("/api/docs").status_code == 200

    assert client.post("/api/v1/products", json={"sku": "X"}).status_code == 401
    res_ok = client.post(
        "/api/v1/products",
        headers={"X-API-Key": "test-api-key"},
        json={
            "sku": "NEW-1",
            "name": "Lens Test",
            "brand_id": 1,
            "category_id": 2,
            "product_type": "lens",
            "condition": "new",
            "price": 5_000_000,
            "stock": 2,
        },
    )
    assert res_ok.status_code == 201
    assert res_ok.headers["Location"].endswith("/api/v1/products/99")
    assert '"Tạo sản phẩm thành công"' in res_ok.get_data(as_text=True)
    assert client.put("/api/v1/products/1", headers={"X-API-Key": "test-api-key"}, json={"name": "A"}).status_code == 200

    res_ord = client.post(
        "/api/v1/orders",
        json={
            "customer_name": "Lê API",
            "phone": "0912345678",
            "shipping_address": "Huế",
            "items": [{"product_id": 1, "quantity": 1}],
        },
    )
    assert res_ord.status_code == 201
    assert res_ord.headers["Location"].endswith("/api/v1/orders/CAM-API-7")

    # 405 JSON cho endpoint API sai HTTP method
    res_405 = client.put("/api/v1/health")
    assert res_405.status_code == 405
    assert "error" in res_405.get_json()

    res_patch = client.patch(
        "/api/v1/orders/7/status",
        headers={"X-API-Key": "test-api-key"},
        json={"status": "Hoàn tất", "note": "Giao xong"},
    )
    assert res_patch.status_code == 200
    assert res_patch.get_json()["order"]["status"] == "Hoàn tất"

    monkeypatch.setattr(
        api_routes,
        "delete_product",
        lambda pid: (_ for _ in ()).throw(AdminBusinessError("Đang có đơn hàng")),
    )
    assert client.delete("/api/v1/products/1", headers={"X-API-Key": "test-api-key"}).status_code == 400

    monkeypatch.setattr(
        api_routes,
        "transition_order_status",
        lambda **kw: (_ for _ in ()).throw(OrderError("Sai chuyển trạng thái")),
    )
    assert client.patch("/api/v1/orders/7/status", headers={"X-API-Key": "test-api-key"}, json={"status": "Sai"}).status_code == 400


def test_csrf_protection_enforced_on_web_post(monkeypatch):
    class _CsrfConfig(TestingConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(_CsrfConfig, skip_db_init=True)
    c = app.test_client()
    # POST không có csrf_token bị chặn và chuyển hướng kèm thông báo
    res = c.post("/compare/toggle/1", follow_redirects=False)
    assert res.status_code == 302


def test_variants_reviews_contact_only_and_rma_routes(client, monkeypatch):
    _patch_catalog(monkeypatch)
    contact_product = {
        **SAMPLE_PRODUCT,
        "id": 9,
        "name": "Ricoh GR IV Monochrome",
        "price": 0,
        "is_contact_only": True,
        "origin_type": "official_new",
        "test_days": 15,
        "gifts_json": ["Tặng Thẻ nhớ SDXC 64GB", "Bộ vệ sinh sensor"],
        "highlights_json": ["Cảm biến đơn sắc chuyên dụng"],
    }
    monkeypatch.setattr(
        shop_routes,
        "get_product_detail",
        lambda pid: {
            "product": contact_product if pid == 9 else SAMPLE_PRODUCT,
            "units": [],
            "images": [],
            "variants": [
                {"id": 21, "product_id": 1, "sku": "A7M4-BODY", "variant_label": "Body Only", "mount_code": "Sony E", "price": 52_900_000, "stock": 3},
                {"id": 22, "product_id": 1, "sku": "A7M4-KIT", "variant_label": "Kit 28-70mm", "mount_code": "Sony E", "price": 57_900_000, "stock": 2},
            ],
            "reviews": [{"reviewer_name": "Bảo", "rating": 5, "comment": "Rất nét"}],
            "compatible": [],
        },
    )
    monkeypatch.setattr(shop_routes, "add_product_review", lambda **kw: 101)
    monkeypatch.setattr(
        shop_routes,
        "create_service_ticket",
        lambda **kw: {"id": 3, "ticket_code": "RMA-2026999", "status": "pending"},
    )
    monkeypatch.setattr(shop_routes, "lookup_warranties", lambda q: [])
    monkeypatch.setattr(
        shop_routes,
        "lookup_service_tickets",
        lambda q: [
            {
                "ticket_code": "RMA-2026999",
                "device_name": "Sony A7 IV",
                "serial_number": "SN-101",
                "service_type": "cleaning_calibration",
                "status": "pending",
                "admin_note": "Đã tiếp nhận",
                "issue_description": "Vệ sinh cảm biến",
            }
        ],
    )

    res_var = client.get("/products/1?variant_id=22")
    assert res_var.status_code == 200
    assert "Kit 28-70mm" in res_var.get_data(as_text=True)

    res_contact = client.get("/products/9")
    assert res_contact.status_code == 200
    assert "Liên hệ" in res_contact.get_data(as_text=True)

    res_block = client.post("/cart/add/9", data={"quantity": 1}, follow_redirects=True)
    assert res_block.status_code == 200
    assert "liên hệ" in res_block.get_data(as_text=True).lower()

    res_rev = client.post(
        "/products/1/reviews",
        data={"reviewer_name": "Minh Anh", "rating": "5", "comment": "Hàng chính hãng rất đẹp"},
        follow_redirects=True,
    )
    assert res_rev.status_code == 200

    res_book = client.get("/warranty?tab=booking")
    assert res_book.status_code == 200
    res_post_rma = client.post(
        "/warranty/ticket",
        data={
            "customer_name": "Trần An",
            "customer_phone": "0909123456",
            "device_name": "Sony A7 IV",
            "serial_number": "SN-101",
            "service_type": "cleaning_calibration",
            "issue_description": "Bụi cảm biến",
        },
        follow_redirects=True,
    )
    assert res_post_rma.status_code == 200
    assert "RMA-2026999" in res_post_rma.get_data(as_text=True)

    # Admin tickets, assign serial & REST instant search / RMA API
    monkeypatch.setattr(
        admin_routes,
        "verify_admin_credentials",
        lambda u, p: {"id": 1, "username": "admin", "full_name": "Admin", "role": "admin"},
    )
    monkeypatch.setattr(
        admin_routes,
        "get_dashboard_metrics",
        lambda: {
            "stats": {"total_products": 10, "pending_orders": 1, "monthly_revenue": 0, "low_stock_count": 0, "open_tickets": 1},
            "condition_split": [],
            "low_stock_products": [],
            "recent_orders": [],
            "daily_labels": [],
            "daily_revenue": [],
        },
    )
    monkeypatch.setattr(
        admin_routes,
        "list_service_tickets",
        lambda status_tab="all", q="": {
            "items": [
                {
                    "id": 3,
                    "ticket_code": "RMA-2026999",
                    "customer_name": "Trần An",
                    "customer_phone": "0909123456",
                    "device_name": "Sony A7 IV",
                    "serial_number": "SN-101",
                    "service_type": "cleaning_calibration",
                    "issue_description": "Bụi cảm biến",
                    "estimated_cost": 0,
                    "shutter_count": 3200,
                    "received_accessories": "Pin zin",
                    "admin_note": "",
                    "status": "pending",
                }
            ],
            "status_counts": {"pending": 1},
            "total_all": 1,
        },
    )
    monkeypatch.setattr(admin_routes, "update_service_ticket", lambda tid, **kw: {"id": tid, "ticket_code": "RMA-2026999"})
    monkeypatch.setattr(admin_routes, "assign_order_item_serial", lambda **kw: "SN-ASSIGNED-1")
    monkeypatch.setattr(
        admin_routes,
        "get_order_detail",
        lambda **kw: {
            "order": {
                "id": 10,
                "order_code": "CAM-10",
                "customer_name": "An",
                "phone": "0909123456",
                "email": "",
                "delivery_method": "pickup",
                "shipping_address": "Huế",
                "payment_method": "cod",
                "total_amount": 52_900_000,
                "status": "Chờ xác nhận",
            },
            "items": [{"id": 1, "product_name_snapshot": "Sony A7 IV", "serial_snapshot": "SN-ASSIGNED-1", "unit_price": 52_900_000, "quantity": 1}],
            "history": [],
            "warranties": [],
            "allowed_next": ["Đã giữ máy"],
        },
    )
    monkeypatch.setattr(admin_routes, "add_product_variant", lambda **kw: 55)
    monkeypatch.setattr(
        admin_routes,
        "get_product_detail",
        lambda pid: {"product": SAMPLE_PRODUCT, "units": [], "variants": [], "images": [], "reviews": [], "compatible": []},
    )
    monkeypatch.setattr(admin_routes, "list_brands", lambda: [{"id": 1, "name": "Sony", "slug": "sony"}])
    monkeypatch.setattr(admin_routes, "list_categories", lambda: [{"id": 1, "name": "Body", "slug": "body"}])

    client.post("/admin/login", data={"username": "admin", "password": "secret"}, follow_redirects=True)
    assert "RMA-2026999" in client.get("/admin/tickets").get_data(as_text=True)
    assert client.post("/admin/tickets/3", data={"status": "inspecting", "estimated_cost": "0"}, follow_redirects=True).status_code == 200
    assert client.post("/admin/orders/10/assign-serial", data={"item_id": "1", "serial_number": "SN-ASSIGNED-1"}, follow_redirects=True).status_code == 200
    assert client.post(
        "/admin/products/1/variants",
        data={"sku": "V-1", "variant_label": "Kit", "mount_code": "Sony E", "price": "55000000", "stock": "2"},
        follow_redirects=True,
    ).status_code == 200

    monkeypatch.setattr(api_routes, "search_products", lambda **kw: {"items": [SAMPLE_PRODUCT], "total": 1})
    monkeypatch.setattr(api_routes, "create_service_ticket", lambda **kw: {"id": 8, "ticket_code": "RMA-API-8", "status": "pending"})
    monkeypatch.setattr(api_routes, "update_service_ticket", lambda tid, **kw: {"id": tid, "ticket_code": "RMA-API-8", "status": kw["status"]})

    assert client.get("/api/v1/products/instant?q=").get_json()["items"] == []
    inst_item = client.get("/api/v1/products/instant?q=Sony").get_json()["items"][0]
    assert inst_item["sku"] == "SN-A7M4-NEW"
    assert "image_url" in inst_item
    res_api_rma = client.post(
        "/api/v1/service-tickets",
        json={"customer_name": "API User", "customer_phone": "0909000111", "device_name": "Canon R50 V", "issue_description": "Kiểm tra"},
    )
    assert res_api_rma.status_code == 201
    assert client.patch("/api/v1/service-tickets/8", json={"status": "inspecting"}).status_code == 401
    assert client.patch(
        "/api/v1/service-tickets/8",
        headers={"X-API-Key": "test-api-key"},
        json={"status": "inspecting", "estimated_cost": 150000},
    ).status_code == 200


def test_video_embed_gallery_and_img_url_helpers(client, monkeypatch):
    _patch_catalog(monkeypatch)
    video_prod = {
        **SAMPLE_PRODUCT,
        "id": 25,
        "image_filename": "https://dslrdanang.vn/wp-content/uploads/2026/12/1-600x600.jpg",
        "video_url": "https://www.youtube.com/watch?v=Ym7qD192IrY",
    }
    monkeypatch.setattr(
        shop_routes,
        "get_product_detail",
        lambda pid: {
            "product": video_prod,
            "units": [],
            "variants": [],
            "images": [
                {"id": 1, "filename": "https://dslrdanang.vn/wp-content/uploads/2026/12/1-600x600.jpg", "is_primary": True},
                {"id": 2, "filename": "img/products/sony-a7m4.jpg", "is_primary": False},
            ],
            "reviews": [],
            "compatible": [],
        },
    )
    res = client.get("/products/25")
    body = res.get_data(as_text=True)
    assert res.status_code == 200
    assert "https://www.youtube.com/embed/Ym7qD192IrY?rel=0" in body
    assert "https://dslrdanang.vn/wp-content/uploads/2026/12/1-600x600.jpg" in body
    assert "/static/img/products/sony-a7m4.jpg" in body
    assert client.get("/products?has_video=1&page=1").status_code == 200

    # Check helper guards directly via Jinja filters
    with client.application.test_request_context():
        yt = client.application.jinja_env.filters["youtube_embed_url"]
        img = client.application.jinja_env.filters["product_img_url"]
        assert yt("https://youtu.be/abcDEF12") == "https://www.youtube.com/embed/abcDEF12?rel=0"
        assert yt("https://evil.example.com/script") == ""
        assert img("https://cdn.example.com/a.jpg") == "https://cdn.example.com/a.jpg"
        assert img("img/products/sony-a7m4.jpg") == "/static/img/products/sony-a7m4.jpg"
        assert img("local.jpg") == "/static/uploads/local.jpg"


def test_healthz_and_db_read_retry(client, monkeypatch):
    from contextlib import contextmanager

    import psycopg

    import shop_camera.db as db_mod

    res_livez = client.get("/healthz")
    assert res_livez.status_code == 200
    assert res_livez.get_json() == {"status": "ok"}

    monkeypatch.setattr(
        api_routes,
        "check_db_health",
        lambda: (_ for _ in ()).throw(RuntimeError("pool timeout")),
    )
    res_503 = client.get("/api/v1/health")
    assert res_503.status_code == 503
    assert res_503.get_json()["database"] == "disconnected"

    attempts = {"n": 0}

    class _FakeCursor:
        def execute(self, sql, params):
            if attempts["n"] == 1:
                raise psycopg.OperationalError("server closed the connection unexpectedly")

        def fetchone(self):
            return {"ok": 1}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class _FakeConn:
        closed = False

        def cursor(self):
            return _FakeCursor()

        def commit(self):
            pass

        def rollback(self):
            pass

    @contextmanager
    def _fake_get_conn():
        attempts["n"] += 1
        yield _FakeConn()

    monkeypatch.setattr(db_mod, "get_conn", _fake_get_conn)
    assert db_mod.fetch_one("SELECT 1 AS ok") == {"ok": 1}
    assert attempts["n"] == 2


def test_resilient_connection_pool_lifecycle(monkeypatch):
    import psycopg
    from psycopg.pq import TransactionStatus

    import shop_camera.db as db_mod

    created = []

    class _MockPgConn:
        transaction_status = TransactionStatus.IDLE

    class _MockConn:
        def __init__(self, idx):
            self.idx = idx
            self.closed = False
            self.broken = False
            self.autocommit = False
            self.pgconn = _MockPgConn()
            self.pinged = 0

        def execute(self, sql):
            self.pinged += 1
            if self.broken:
                raise psycopg.OperationalError("dead socket")

        def close(self):
            self.closed = True

    def _fake_connect(dsn, **kwargs):
        if kwargs.get("_fail"):
            raise psycopg.OperationalError("transient error")
        c = _MockConn(len(created) + 1)
        created.append(c)
        return c

    monkeypatch.setattr(db_mod.psycopg, "connect", _fake_connect)
    monkeypatch.setattr(db_mod.time, "sleep", lambda _: None)

    pool = db_mod.ResilientConnectionPool("postgresql://test", max_size=2, ping_after_idle=-1.0)
    with pool.connection() as c1:
        assert c1.idx == 1
    assert pool.get_stats()["pool_available"] == 1

    # Healthy idle connection is reused after ping
    with pool.connection() as c_reuse:
        assert c_reuse.idx == 1
        assert c_reuse.pinged >= 1

    # Broken pooled connection is evicted and replaced cleanly
    created[0].broken = True
    with pool.connection() as c2:
        assert c2.idx == 2
        assert created[0].closed is True

    # Failed connect when pool empty releases semaphore cleanly so next request still works
    created[1].broken = True
    monkeypatch.setattr(
        db_mod.psycopg,
        "connect",
        lambda dsn, **kw: (_ for _ in ()).throw(psycopg.OperationalError("wake up")),
    )
    with pytest.raises(psycopg.OperationalError):
        with pool.connection():
            pass

    monkeypatch.setattr(db_mod.psycopg, "connect", _fake_connect)
    with pool.connection() as c3:
        assert c3.idx == 3

    pool.close()
    assert created[2].closed is True
    assert pool.get_stats()["pool_available"] == 0


def test_locations_checkout_ship_and_order_tracking_routes(client, monkeypatch):
    import shop_camera.routes.api as api_routes

    _patch_catalog(monkeypatch)
    monkeypatch.setattr(
        api_routes,
        "list_provinces",
        lambda: [{"code": 46, "name": "Thành phố Huế"}],
    )
    monkeypatch.setattr(
        api_routes,
        "list_wards",
        lambda code: [{"code": 4601, "name": "Phường Thuận Hóa"}] if code == 46 else [],
    )
    res_p = client.get("/api/v1/locations/provinces")
    assert res_p.status_code == 200
    assert res_p.get_json()["items"][0]["name"] == "Thành phố Huế"

    res_w = client.get("/api/v1/locations/provinces/46/wards")
    assert res_w.status_code == 200
    assert res_w.get_json()["items"][0]["name"] == "Phường Thuận Hóa"
    assert client.get("/api/v1/locations/provinces/0/wards").status_code == 400

    # Ship validation rejects free-text without administrative province/ward
    monkeypatch.setattr(
        shop_routes,
        "get_cart_details",
        lambda raw, **kw: {
            "items": [{"product": SAMPLE_PRODUCT, "quantity": 1, "unit_price": 52_900_000, "line_total": 52_900_000}],
            "updated_session_cart": raw,
            "subtotal": 52_900_000,
            "shipping_fee": 0,
            "deposit_amount": 5_290_000,
            "grand_total": 52_900_000,
            "total_qty": 1,
            "mount_warnings": [],
        },
    )
    captured = {}

    def _fake_create_order(**kw):
        captured.update(kw)
        return {"id": 11, "order_code": "CAM-2026-SHIP", "status": "Chờ xác nhận"}

    monkeypatch.setattr(shop_routes, "create_order", _fake_create_order)
    monkeypatch.setattr(
        shop_routes,
        "get_order_detail",
        lambda **kw: {
            "order": {
                "id": 11,
                "order_code": "CAM-2026-SHIP",
                "customer_name": "Lê An",
                "phone": "0912345678",
                "delivery_method": "ship",
                "shipping_address": "77 Nguyễn Huệ, Phường Thuận Hóa, Thành phố Huế",
                "shipping_fee": 0,
                "total_amount": 52_900_000,
                "status": "Chờ xác nhận",
            },
            "items": [],
            "history": [],
            "warranties": [],
            "allowed_next": [],
        },
    )

    with client.session_transaction() as sess:
        sess["cart"] = {"1": 1}

    bad_ship = client.post(
        "/checkout",
        data={
            "customer_name": "Lê An",
            "phone": "0912345678",
            "delivery_method": "ship",
            "shipping_address": "âm phủ",
            "payment_method": "cod",
        },
    )
    assert bad_ship.status_code == 200
    assert "Vui lòng chọn Tỉnh" in bad_ship.get_data(as_text=True)

    ok_ship = client.post(
        "/checkout",
        data={
            "customer_name": "Lê An",
            "phone": "0912345678",
            "delivery_method": "ship",
            "province_name": "Thành phố Huế",
            "ward_name": "Phường Thuận Hóa",
            "street_address": "77 Nguyễn Huệ",
            "payment_method": "cod",
        },
        follow_redirects=True,
    )
    assert ok_ship.status_code == 200
    assert captured["shipping_address"] == "77 Nguyễn Huệ, Phường Thuận Hóa, Thành phố Huế"
    assert captured["shipping_province"] == "Thành phố Huế"
    assert captured["shipping_ward"] == "Phường Thuận Hóa"

    # Tracking & self-cancel
    monkeypatch.setattr(
        shop_routes,
        "lookup_orders",
        lambda q: [
            {
                "id": 11,
                "order_code": "CAM-2026-SHIP",
                "customer_name": "Lê An",
                "phone": "0912345678",
                "delivery_method": "ship",
                "shipping_address": "77 Nguyễn Huệ, Phường Thuận Hóa, Thành phố Huế",
                "total_amount": 52_900_000,
                "status": "Chờ xác nhận",
                "item_count": 1,
                "first_item": "Sony Alpha A7 IV Body",
                "created_at": None,
            }
        ],
    )
    res_track = client.get("/orders/track?q=0912345678")
    assert res_track.status_code == 200
    assert "CAM-2026-SHIP" in res_track.get_data(as_text=True)

    monkeypatch.setattr(
        shop_routes,
        "cancel_customer_order",
        lambda **kw: {"id": 11, "order_code": "CAM-2026-SHIP", "status": "Đã huỷ"},
    )
    res_cancel = client.post(
        "/orders/CAM-2026-SHIP/cancel",
        data={"confirm_phone": "0912345678"},
        follow_redirects=True,
    )
    assert res_cancel.status_code == 200
    assert "Đã hủy đơn CAM-2026-SHIP" in res_cancel.get_data(as_text=True)


def test_customer_account_and_admin_crm_routes(client, monkeypatch):
    _patch_catalog(monkeypatch)
    monkeypatch.setattr(
        shop_routes,
        "register_customer",
        lambda **kw: {"id": 7, "full_name": kw["full_name"], "phone": kw["phone"], "email": kw["email"]},
    )
    monkeypatch.setattr(
        shop_routes,
        "get_customer_by_id",
        lambda cid: {"id": 7, "full_name": "Lê Minh", "phone": "0912345678", "email": "minh@example.com"},
    )
    monkeypatch.setattr(shop_routes, "list_customer_orders", lambda cid: [])
    monkeypatch.setattr(
        shop_routes,
        "list_customer_addresses",
        lambda cid: [
            {
                "id": 21,
                "recipient_name": "Lê Minh",
                "phone": "0912345678",
                "province_name": "Thành phố Huế",
                "ward_name": "Phường Thuận Hóa",
                "street_address": "77 Nguyễn Huệ",
                "is_default": True,
            }
        ],
    )

    res_reg = client.post(
        "/account/register",
        data={
            "full_name": "Lê Minh",
            "phone": "0912345678",
            "email": "minh@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
        follow_redirects=True,
    )
    assert res_reg.status_code == 200
    assert "77 Nguyễn Huệ" in res_reg.get_data(as_text=True)

    monkeypatch.setattr(shop_routes, "add_customer_address", lambda cid, **kw: {"id": 22})
    assert (
        client.post(
            "/account/addresses/add",
            data={
                "recipient_name": "Lê Minh",
                "phone": "0912345678",
                "province_name": "Thành phố Huế",
                "ward_name": "Phường Phú Xuân",
                "street_address": "10 Lê Lợi",
            },
            follow_redirects=True,
        ).status_code
        == 200
    )
    monkeypatch.setattr(shop_routes, "set_default_customer_address", lambda cid, aid: None)
    assert client.post("/account/addresses/21/default", follow_redirects=True).status_code == 200
    monkeypatch.setattr(shop_routes, "delete_customer_address", lambda cid, aid: None)
    assert client.post("/account/addresses/21/delete", follow_redirects=True).status_code == 200

    assert client.post("/account/logout", follow_redirects=True).status_code == 200

    # Admin CRM routes
    monkeypatch.setattr(
        admin_routes,
        "admin_list_customers",
        lambda **kw: {
            "items": [
                {
                    "id": 7,
                    "full_name": "Lê Minh",
                    "phone": "0912345678",
                    "email": "minh@example.com",
                    "is_active": True,
                    "order_count": 1,
                    "total_spent": 15_000_000,
                    "created_at": None,
                }
            ],
            "total": 1,
            "page": 1,
            "total_pages": 1,
            "has_prev": False,
            "has_next": False,
        },
    )
    monkeypatch.setattr(
        admin_routes,
        "toggle_customer_active",
        lambda cid: {"id": cid, "full_name": "Lê Minh", "is_active": False},
    )
    with client.session_transaction() as sess:
        sess["admin_user"] = {"id": 1, "username": "admin", "role": "admin"}

    res_crm = client.get("/admin/customers")
    assert res_crm.status_code == 200
    assert "Lê Minh" in res_crm.get_data(as_text=True)
    assert client.post("/admin/customers/7/toggle", follow_redirects=True).status_code == 200


def test_sepay_ipn_return_and_admin_confirm_routes(client, monkeypatch):
    _patch_catalog(monkeypatch)
    client.application.config["SEPAY_ENV"] = "sandbox"
    client.application.config["SEPAY_MERCHANT_ID"] = "M-TEST"
    client.application.config["SEPAY_SECRET_KEY"] = "S-TEST"

    monkeypatch.setattr(
        shop_routes,
        "get_order_detail",
        lambda **kw: {
            "order": {
                "id": 55,
                "order_code": "CAM-2026-SEPAY",
                "customer_name": "Lê An",
                "phone": "0912345678",
                "delivery_method": "ship",
                "shipping_address": "77 Nguyễn Huệ, Huế",
                "shipping_fee": 0,
                "total_amount": 10_000_000,
                "deposit_amount": 0,
                "payment_method": "bank_transfer",
                "payment_status": "unpaid",
                "status": "Chờ xác nhận",
            },
            "items": [],
            "history": [],
            "warranties": [],
        },
    )
    res_order = client.get("/orders/CAM-2026-SEPAY")
    assert res_order.status_code == 200
    body_order = res_order.get_data(as_text=True)
    assert "pay-sandbox.sepay.vn" in body_order
    assert "Thanh toán trực tuyến qua SePay" in body_order

    res_ret = client.get("/payments/sepay/return?order=CAM-2026-SEPAY&status=success", follow_redirects=True)
    assert res_ret.status_code == 200
    assert "đồng bộ xác nhận tự động qua IPN" in res_ret.get_data(as_text=True)

    monkeypatch.setattr(api_routes, "process_sepay_ipn", lambda auth, payload: "PAID")
    res_ipn_ok = client.post(
        "/api/v1/payments/sepay/ipn",
        headers={"Authorization": "Bearer IPN-OK"},
        json={"notification_type": "ORDER_PAID"},
    )
    assert res_ipn_ok.status_code == 200
    assert res_ipn_ok.get_json()["result"] == "PAID"

    def _raise_ipn(auth, payload):
        raise SepayError("Sai secret IPN", 401)

    monkeypatch.setattr(api_routes, "process_sepay_ipn", _raise_ipn)
    res_ipn_bad = client.post("/api/v1/payments/sepay/ipn", json={"notification_type": "ORDER_PAID"})
    assert res_ipn_bad.status_code == 401

    monkeypatch.setattr(
        admin_routes,
        "get_order_detail",
        lambda **kw: {
            "order": {
                "id": 55,
                "order_code": "CAM-2026-SEPAY",
                "customer_name": "Lê An",
                "phone": "0912345678",
                "delivery_method": "ship",
                "shipping_address": "Huế",
                "total_amount": 10_000_000,
                "payment_method": "bank_transfer",
                "payment_status": "paid",
                "payment_ref": "TX-55",
                "status": "Đã giữ máy",
            },
            "items": [],
            "history": [],
            "warranties": [],
            "allowed_next": ["Đang giao"],
        },
    )
    monkeypatch.setattr(admin_routes, "confirm_order_payment_manual", lambda *a, **kw: {"id": 55})
    with client.session_transaction() as sess:
        sess["admin_user"] = {"id": 1, "username": "admin", "role": "admin"}

    res_adm_pay = client.post(
        "/admin/orders/55/confirm-payment",
        data={"paid_amount": "10000000", "payment_ref": "VCB-55"},
        follow_redirects=True,
    )
    assert res_adm_pay.status_code == 200
    assert "Đã ghi nhận thanh toán đơn hàng thành công" in res_adm_pay.get_data(as_text=True)

    # Password toggle & compact profile check
    reg_html = client.get("/account/register").get_data(as_text=True)
    assert reg_html.count('class="btn btn-outline-secondary password-toggle-btn"') == 2
    login_html = client.get("/account/login").get_data(as_text=True)
    assert 'class="btn btn-outline-secondary password-toggle-btn"' in login_html

    # Admin orders table time column + valid status tabs + VN timezone filter
    from datetime import datetime, timezone

    monkeypatch.setattr(
        admin_routes,
        "list_orders",
        lambda **kw: {
            "items": [
                {
                    "id": 91,
                    "order_code": "CAM-20261204-TIME",
                    "created_at": datetime(2026, 12, 4, 16, 5, tzinfo=timezone.utc),
                    "customer_name": "Lê An",
                    "phone": "0912345678",
                    "delivery_method": "ship",
                    "total_amount": 500_000,
                    "status": "Đã giữ máy",
                    "payment_status": "partial",
                }
            ],
            "status_counts": {"Chờ xác nhận": 0, "Đã giữ máy": 1},
            "total_all": 1,
            "filtered_count": 1,
            "filtered_value": 500_000,
            "page": 1,
            "total_pages": 1,
        },
    )
    adm_orders_html = client.get("/admin/orders").get_data(as_text=True)
    assert "<th>Thời gian</th>" in adm_orders_html
    assert "04/12/2026 23:05" in adm_orders_html
    assert "Đã giữ máy (1)" in adm_orders_html


def test_buy_now_pii_masking_and_payment_switch_routes(client, monkeypatch):
    _patch_catalog(monkeypatch)
    monkeypatch.setattr(shop_routes, "get_product_detail", lambda pid: {"product": SAMPLE_PRODUCT, "variants": []})

    # Mua ngay -> chuyển thẳng sang /checkout
    res_buy = client.post("/cart/add/1", data={"quantity": 1, "intent": "buy_now"})
    assert res_buy.status_code == 302
    assert res_buy.headers["Location"].endswith("/checkout")

    # /orders/track & /orders/<code> che PII khi chưa xác thực, mở khóa khi ?verify_phone=5678
    sample_order = {
        "id": 77,
        "order_code": "CAM-2026-MASK",
        "customer_name": "Nguyễn Văn An",
        "phone": "0912345678",
        "email": "an@example.com",
        "delivery_method": "ship",
        "shipping_province": "Thành phố Huế",
        "shipping_ward": "Phường Thuận Hóa",
        "shipping_street": "149 Phan Bội Châu",
        "shipping_address": "149 Phan Bội Châu, Phường Thuận Hóa, Thành phố Huế",
        "shipping_fee": 0,
        "total_amount": 52_900_000,
        "deposit_amount": 0,
        "payment_method": "bank_transfer",
        "payment_status": "unpaid",
        "status": "Chờ xác nhận",
        "item_count": 1,
        "first_item": "Sony Alpha A7 IV Body",
        "created_at": None,
    }
    monkeypatch.setattr(shop_routes, "lookup_orders", lambda q: [sample_order])
    track_html = client.get("/orders/track?q=0912345678").get_data(as_text=True)
    assert "091****678" in track_html
    assert "149 Phan Bội Châu" not in track_html
    assert "Phường Thuận Hóa" in track_html

    monkeypatch.setattr(
        shop_routes,
        "get_order_detail",
        lambda **kw: {"order": sample_order, "items": [], "history": [], "warranties": []},
    )
    masked_detail = client.get("/orders/CAM-2026-MASK").get_data(as_text=True)
    assert "149 Phan Bội Châu" not in masked_detail
    assert "091****678" in masked_detail

    unlocked_detail = client.get("/orders/CAM-2026-MASK?verify_phone=5678").get_data(as_text=True)
    assert "149 Phan Bội Châu" in unlocked_detail
    assert "0912345678" in unlocked_detail

    # Đổi phương thức thanh toán sau khi đã xác thực session
    monkeypatch.setattr(
        shop_routes,
        "switch_unpaid_order_payment_method",
        lambda **kw: {"order_code": "CAM-2026-MASK", "payment_method": kw["new_payment_method"]},
    )
    res_sw = client.post(
        "/orders/CAM-2026-MASK/payment-method",
        data={"new_payment_method": "cod"},
        follow_redirects=True,
    )
    assert res_sw.status_code == 200
    assert "COD" in res_sw.get_data(as_text=True)

    # REST API che PII khi không có X-API-Key
    monkeypatch.setattr(
        api_routes,
        "get_order_detail",
        lambda **kw: {"order": sample_order, "items": [], "history": [], "warranties": []},
    )
    api_public = client.get("/api/v1/orders/CAM-2026-MASK").get_json()
    assert api_public["order"]["pii_masked"] is True
    assert api_public["order"]["phone"] == "091****678"
    assert "149 Phan Bội Châu" not in api_public["order"]["shipping_address"]

    api_auth = client.get("/api/v1/orders/CAM-2026-MASK", headers={"X-API-Key": "test-api-key"}).get_json()
    assert api_auth["order"]["phone"] == "0912345678"
    assert "149 Phan Bội Châu" in api_auth["order"]["shipping_address"]


def test_feedback_upgrades_card_cta_category_images_marquee_and_review_gate(client, monkeypatch):
    _patch_catalog(monkeypatch)
    sample_lens = {
        **SAMPLE_PRODUCT,
        "id": 2,
        "name": "Gimbal Chống Rung Pro",
        "category_slug": "gimbal",
        "product_type": "gimbal",
        "image_filename": "",
    }
    monkeypatch.setattr(
        shop_routes,
        "search_products",
        lambda **kw: {
            "items": [SAMPLE_PRODUCT, sample_lens],
            "total": 2,
            "page": 1,
            "per_page": 12,
            "total_pages": 1,
            "has_prev": False,
            "has_next": False,
        },
    )
    monkeypatch.setattr(
        shop_routes,
        "get_recent_reviews",
        lambda limit=12: [
            {
                "id": 1,
                "product_id": 1,
                "reviewer_name": "Hoàng Gia Huy",
                "rating": 5,
                "comment": "Máy chuẩn chính hãng",
                "product_name": "Sony Alpha A7 IV Body",
                "image_filename": "",
                "category_slug": "may-anh",
                "product_type": "body",
                "price": 52900000,
                "is_contact_only": False,
                "brand_name": "Sony",
            },
            {
                "id": 2,
                "product_id": 2,
                "reviewer_name": "Trần Khánh",
                "rating": 5,
                "comment": "Chống rung rất mượt",
                "product_name": "Gimbal Chống Rung Pro",
                "image_filename": "",
                "category_slug": "gimbal",
                "product_type": "gimbal",
                "price": 9900000,
                "is_contact_only": False,
                "brand_name": "DJI",
            },
        ],
    )

    res = client.get("/products")
    html = res.get_data(as_text=True)
    assert res.status_code == 200
    assert "Mua ngay" in html
    assert 'name="intent" value="buy_now"' in html
    assert 'name="intent" value="cart"' in html
    assert "/static/img/categories/gimbal.jpg" in html
    assert "review-marquee-track" in html
    assert "5.0★ Chuẩn kiểm định" in html

    # Verified product_img_url fallback across categories without changing explicit filename logic
    with client.application.test_request_context():
        img = client.application.jinja_env.filters["product_img_url"]
        assert img("", "action-cam") == "/static/img/categories/action-cam.jpg"
        assert img("", "tu-chong-am") == "/static/img/categories/tu-chong-am.jpg"
        assert img("") == ""

    # Verified purchase gate on product reviews
    monkeypatch.setattr(
        shop_routes,
        "get_product_detail",
        lambda pid: {
            "product": sample_lens,
            "units": [],
            "variants": [],
            "images": [],
            "reviews": [],
            "compatible": [],
        },
    )
    saved_calls = []
    monkeypatch.setattr(shop_routes, "add_product_review", lambda **kw: saved_calls.append(kw) or 88)

    res_detail_theme = client.get("/products/2")
    detail_html = res_detail_theme.get_data(as_text=True)
    assert res_detail_theme.status_code == 200
    assert "detail-price-panel" in detail_html
    assert "sc-reading-surface" in detail_html
    assert "background: #f8fafc" not in detail_html

    res_css = client.get("/static/css/storefront.css")
    css_text = res_css.get_data(as_text=True)
    assert res_css.status_code == 200
    assert "--foreground-dark: #e2e8f0;" in css_text
    assert "--reading-surface-light: #f8fafc;" in css_text

    # 1. Unverified guest post -> blocked
    monkeypatch.setattr(
        shop_routes,
        "check_review_eligibility",
        lambda pid, **kw: {
            "allowed": False,
            "already_reviewed": False,
            "reason": "Chỉ khách hàng đã mua sản phẩm và có đơn hàng 'Hoàn tất' mới được gửi đánh giá.",
        },
    )
    res_blocked = client.post(
        "/products/2/reviews",
        data={"reviewer_name": "Spammer", "rating": "5", "comment": "Spam"},
        follow_redirects=True,
    )
    assert res_blocked.status_code == 200
    assert saved_calls == []
    assert "Hoàn tất" in res_blocked.get_data(as_text=True)

    # 2. Verified buyer with completed order -> allowed and records order_id
    monkeypatch.setattr(
        shop_routes,
        "check_review_eligibility",
        lambda pid, **kw: {
            "allowed": True,
            "already_reviewed": False,
            "order_id": 77,
            "order_code": "SC-20261210-777",
            "customer_id": 15,
            "customer_name": "Nguyễn Tuấn",
            "reason": "",
        },
    )
    res_ok = client.post(
        "/products/2/reviews",
        data={"reviewer_name": "Nguyễn Tuấn", "rating": "5", "comment": "Giao nhanh, chuẩn hãng"},
        follow_redirects=True,
    )
    assert res_ok.status_code == 200
    assert len(saved_calls) == 1
    assert saved_calls[0]["order_id"] == 77
    assert saved_calls[0]["customer_id"] == 15


def test_pagination_windowing_filter_preservation_and_admin_pages(client, monkeypatch):
    _patch_catalog(monkeypatch)
    monkeypatch.setattr(
        shop_routes,
        "search_products",
        lambda **kw: {
            "items": [SAMPLE_PRODUCT],
            "total": 240,
            "page": 3,
            "per_page": 12,
            "total_pages": 20,
            "has_prev": True,
            "has_next": True,
        },
    )
    res_shop = client.get("/products?condition=used&page=3")
    shop_html = res_shop.get_data(as_text=True)
    assert res_shop.status_code == 200
    assert "condition=used" in shop_html
    assert "page=20" in shop_html
    assert "page=10" not in shop_html

    with client.session_transaction() as sess:
        sess["admin_user"] = {"id": 1, "username": "admin", "role": "admin"}

    monkeypatch.setattr(
        admin_routes,
        "search_products",
        lambda **kw: {
            "items": [SAMPLE_PRODUCT],
            "total": 984,
            "page": 5,
            "per_page": 8,
            "total_pages": 123,
            "has_prev": True,
            "has_next": True,
        },
    )
    monkeypatch.setattr(admin_routes, "list_brands", lambda: [{"id": 1, "name": "Sony", "slug": "sony"}])
    monkeypatch.setattr(admin_routes, "list_categories", lambda: [{"id": 1, "name": "Máy ảnh", "slug": "may-anh"}])
    res_ap = client.get("/admin/products?condition=used&stock_filter=low&page=5")
    ap_html = res_ap.get_data(as_text=True)
    assert res_ap.status_code == 200
    assert "page=123" in ap_html
    assert "page=50" not in ap_html
    assert "condition=used" in ap_html
    assert "stock_filter=low" in ap_html

    monkeypatch.setattr(
        admin_routes,
        "list_orders",
        lambda **kw: {
            "items": [],
            "page": 2,
            "per_page": 10,
            "total_pages": 4,
            "has_prev": True,
            "has_next": True,
            "status_counts": {},
            "total_all": 35,
            "filtered_count": 35,
            "filtered_value": 0,
        },
    )
    res_ao = client.get("/admin/orders?status=Ch%E1%BB%9D+x%C3%A1c+nh%E1%BA%ADn&page=2")
    ao_html = res_ao.get_data(as_text=True)
    assert res_ao.status_code == 200
    assert "Phân trang danh sách đơn hàng" in ao_html
    assert "page=4" in ao_html

    monkeypatch.setattr(
        admin_routes,
        "admin_list_customers",
        lambda **kw: {
            "items": [],
            "total": 32,
            "page": 2,
            "per_page": 15,
            "total_pages": 3,
            "has_prev": True,
            "has_next": True,
        },
    )
    res_ac = client.get("/admin/customers?q=090&page=2")
    ac_html = res_ac.get_data(as_text=True)
    assert res_ac.status_code == 200
    assert "Phân trang danh sách khách hàng" in ac_html
    assert "q=090" in ac_html
    assert "page=3" in ac_html
