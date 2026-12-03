# Bản đồ Ánh xạ Chức năng → Mã nguồn (`FEATURE_MAP.md`)

> Tài liệu tra cứu nhanh 1-1 phục vụ kiểm tra mã nguồn và bảo vệ đồ án. Mỗi dòng chỉ rõ đường dẫn từ **URL → Hàm Route → Hàm Service/SQL → Bảng DB / Session → Template**.
> Có thể kiểm chứng danh sách route trực tiếp bằng lệnh: `flask --app app routes`.

## 1. Luồng Khách hàng (Storefront SSR)

| Chức năng | URL & Method | Route (`shop_camera/routes/`) | Nghiệp vụ & SQL (`shop_camera/services/`) | Dữ liệu (`DB / Session`) | Giao diện (`templates/`) |
|---|---|---|---|---|---|
| Trang chủ & Lọc thiết bị (hãng, ngàm, tình trạng, giá) | `GET /`, `GET /products` | `shop.py :: product_list()` | `catalog.py :: search_products()`, `list_brands()`, `list_categories()`, `list_mount_types()` | `products`, `brands`, `categories` | `products.html` |
| Chi tiết thiết bị, Serial/Shot & Gợi ý khớp ngàm | `GET /products/<int:product_id>` | `shop.py :: product_detail()` | `catalog.py :: get_product_detail()`, `get_compatible_products()` | `products`, `product_units`, `product_images` | `product_detail.html` |
| So sánh thông số (tối đa 3 máy) | `GET /compare`, `POST /compare/toggle/<id>` | `shop.py :: compare_page()`, `toggle_compare()` | `catalog.py :: get_compare_products()` | `session["compare"]`, `products` | `compare.html` |
| Giỏ hàng (giá live DB + cảnh báo lệch ngàm) | `GET /cart`, `POST /cart/add/<id>`, `POST /cart/update/<id>/<action>`, `POST /cart/clear` | `shop.py :: view_cart()`, `add_to_cart()`, `update_cart()`, `clear_cart()` | `cart.py :: get_cart_details()`, `check_mount_compatibility()` | `session["cart"]` (`{id: qty}`), `products` | `cart.html` |
| Đặt hàng nguyên tử (`FOR UPDATE`) | `GET/POST /checkout` | `shop.py :: checkout()` | `orders.py :: create_order()` + `forms.py :: CheckoutForm` | `orders`, `order_items`, `order_status_history`, `product_units` | `checkout.html` |
| Biên nhận đơn hàng | `GET /orders/<order_code>` | `shop.py :: order_confirmation()` | `orders.py :: get_order_detail()` | `orders`, `order_items`, `order_status_history`, `warranties` | `order_success.html` |
| Tra cứu bảo hành điện tử | `GET /warranty?q=...` | `shop.py :: warranty_lookup()` | `warranty.py :: lookup_warranties()` | `warranties`, `products`, `orders` | `warranty.html` |

## 2. Luồng Quản trị viên (Admin Portal)

| Chức năng | URL & Method | Route (`shop_camera/routes/admin.py`) | Nghiệp vụ & SQL (`shop_camera/services/`) | Dữ liệu DB | Giao diện (`templates/admin/`) |
|---|---|---|---|---|---|
| Đăng nhập / Đăng xuất Admin | `GET/POST /admin/login`, `POST /admin/logout` | `admin.py :: login()`, `logout()`, `@admin_required` | `admin.py :: verify_admin_credentials()` | `users`, `session["admin_user"]` | `login.html` |
| Dashboard thống kê & doanh thu 7 ngày | `GET /admin/`, `GET /admin/dashboard` | `admin.py :: dashboard()` | `admin.py :: get_dashboard_metrics()` | `products`, `orders`, `warranties` | `dashboard.html` |
| Quản lý Sản phẩm, Upload ảnh & Serial/Shot | `GET /admin/products`, `GET/POST /admin/products/new`, `GET/POST /admin/products/<id>/edit`, `POST .../units`, `POST .../delete` | `admin.py :: products()`, `add_product()`, `edit_product()`, `add_unit()`, `remove_product()` | `admin.py :: create_product()`, `update_product()`, `delete_product()`, `add_product_unit()`, `save_uploaded_image()` | `products`, `product_units`, `order_items` | `products.html`, `product_form.html` |
| Quản lý Hãng & Danh mục | `GET/POST /admin/brands`, `POST .../delete`, `GET/POST /admin/categories`, `POST .../delete` | `admin.py :: brands()`, `remove_brand()`, `categories()`, `remove_category()` | `admin.py :: create_brand()`, `delete_brand()`, `create_category()`, `delete_category()` | `brands`, `categories`, `products` | `brands.html`, `categories.html` |
| Quản lý Đơn hàng & Máy trạng thái | `GET /admin/orders`, `GET/POST /admin/orders/<id>` | `admin.py :: orders()`, `order_detail()` | `orders.py :: list_orders()`, `get_order_detail()`, `transition_order_status()` | `orders`, `order_items`, `order_status_history`, `product_units`, `warranties` | `orders.html`, `order_detail.html` |

## 3. Luồng REST API v1 & Hạ tầng dùng chung

| Thành phần | Đường dẫn | Nơi cài đặt | Ghi chú kỹ thuật |
|---|---|---|---|
| Health check & Danh mục API | `GET /api/v1/health`, `/brands`, `/categories`, `/products`, `/compare`, `/warranties/lookup` | `shop_camera/routes/api.py` | Trả JSON tiếng Việt có dấu (`ensure_ascii=False`) |
| Ghi dữ liệu qua API (`X-API-Key`) | `POST/PUT/DELETE /api/v1/products`, `POST /api/v1/orders`, `PATCH /api/v1/orders/<id>/status` | `shop_camera/routes/api.py :: @api_key_required` | Trả mã `201` kèm header `Location`; miễn CSRF cookie trên `/api/` |
| OpenAPI JSON & Swagger UI | `GET /api/v1/openapi.json`, `GET /api/docs` | `shop_camera/routes/api.py :: openapi_spec()`, `swagger_ui()` | `templates/api_docs.html` |
| Khởi tạo App, CSRF & Xử lý lỗi | `create_app()`, `CSRFProtect`, `@app.errorhandler(400/404/405/500)` | `shop_camera/__init__.py` | Phân tách JSON cho `/api/*` và `error.html` cho giao diện web |
| Kết nối PostgreSQL Pool | `init_db_pool()`, `get_conn()`, `fetch_all()`, `fetch_one()`, `execute_sql()` | `shop_camera/db.py`, `shop_camera/sql/schema.sql` | `psycopg` v3 + `psycopg_pool`, SQL tham số hóa `%s` |
