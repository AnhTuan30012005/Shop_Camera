"""Kiểm thử toàn diện Flask Routes (Storefront & Admin) và REST API v1."""

import pytest

from shop_camera import create_app
from shop_camera.config import TestingConfig
from shop_camera.routes import admin as admin_routes
from shop_camera.routes import api as api_routes
from shop_camera.routes import shop as shop_routes
from shop_camera.services.admin import AdminBusinessError
from shop_camera.services.orders import OrderError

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
