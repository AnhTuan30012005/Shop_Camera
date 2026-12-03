# Tài Liệu Phát Triển (Developer Guide)

Tài liệu kỹ thuật dành cho lập trình viên tham gia bảo trì, mở rộng và triển khai **Shop_Camera**.

---

## 1. Kiến trúc Tổng thể

Ứng dụng được tổ chức theo kiến trúc phân lớp 3 tầng trên nền **Flask Application Factory** + **PostgreSQL thuần (`psycopg` v3 & `psycopg_pool`)**:

```text
Shop_Camera/
├── app.py                          # Entry point WSGI cho Gunicorn / local run
├── pyproject.toml                  # Đóng gói chuẩn PEP 621, cấu hình ruff & pytest-cov
├── Dockerfile / docker-compose.yml # Đóng gói container kèm PostgreSQL 16
├── render.yaml                     # Cấu hình triển khai Render Web Service
├── shop_camera/
│   ├── __init__.py                 # create_app(), filter vnd, context processor, CLI
│   ├── config.py                   # Nạp biến môi trường (.env) & ngưỡng nghiệp vụ
│   ├── db.py                       # ConnectionPool PostgreSQL, fetch_all/fetch_one/execute_sql
│   ├── seed.py                     # Dữ liệu mẫu v1 (đang phục vụ production v1)
│   ├── seed_v2.py                  # Dữ liệu mẫu v2 (17 bảng chuẩn ngành máy ảnh)
│   ├── forms.py                    # Biểu mẫu Flask-WTF & trình kiểm tra hợp lệ
│   ├── sql/
│   │   ├── schema.sql              # DDL PostgreSQL v1 (10 bảng đang chạy production)
│   │   └── schema_v2.sql           # DDL PostgreSQL v2 (17 bảng chuẩn hóa toàn diện)
│   ├── services/                   # Tầng xử lý nghiệp vụ thuần (SQL tham số hóa %s)
│   ├── routes/                     # Tầng điều hướng Web SSR, Admin & REST API v1
│   └── templates/                  # Giao diện Jinja2 + Bootstrap 5
└── tests/                          # Bộ kiểm thử pytest (Unit, Route/API, Postgres Live)
```

---

## 2. Sơ đồ Thực thể Kết hợp v2 (17 bảng PostgreSQL — [schema_v2.sql](../shop_camera/sql/schema_v2.sql))

```mermaid
erDiagram
    CATEGORIES ||--o{ CATEGORIES : "parent_id"
    CATEGORIES ||--o{ PRODUCTS : "classifies"
    BRANDS ||--o{ PRODUCTS : "manufactures"
    CAMERA_MOUNTS ||--o{ PRODUCTS : "default_mount"
    CAMERA_MOUNTS ||--o{ PRODUCT_VARIANTS : "variant_mount"
    PRODUCTS ||--|{ PRODUCT_VARIANTS : "has_variants"
    PRODUCTS ||--o{ PRODUCT_IMAGES : "has_media"

    GIFT_BOXES ||--|{ GIFT_BOX_ITEMS : "contains"
    GIFT_BOXES ||--o{ PRODUCTS : "attaches"
    PRODUCT_VARIANTS ||--o{ GIFT_BOX_ITEMS : "physical_gift"

    PRODUCT_VARIANTS ||--o{ INVENTORY_UNITS : "tracks_serial"
    CUSTOMERS ||--o{ INVENTORY_UNITS : "first_owner"

    CUSTOMERS ||--o{ ORDERS : "places"
    ORDERS ||--|{ ORDER_ITEMS : "contains"
    PRODUCT_VARIANTS ||--o{ ORDER_ITEMS : "ordered"
    INVENTORY_UNITS ||--o| ORDER_ITEMS : "assigned_to"
    ORDERS ||--o{ PAYMENT_TRANSACTIONS : "pays"
    ORDERS ||--o{ ORDER_STATUS_HISTORY : "logs"

    CUSTOMERS ||--o{ SERVICE_TICKETS : "submits"
    INVENTORY_UNITS ||--o{ SERVICE_TICKETS : "serviced_in"
    CUSTOMERS ||--o{ TRADE_IN_REQUESTS : "requests"
    ORDERS ||--o| TRADE_IN_REQUESTS : "trade_credit"

    USERS ||--o{ ORDER_STATUS_HISTORY : "handled_by"
    USERS ||--o{ SERVICE_TICKETS : "assigned_tech"
```

### Quy tắc Bảo toàn Dữ liệu Nghiệp vụ trong Schema v2
1. **Tách `brands`, `categories` và `camera_mounts`:** Loại bỏ hoàn toàn lỗi gán nhầm hãng hoặc sai chính tả tên ngàm; ống kính đa ngàm có giá và tồn kho riêng trên từng `product_variants`.
2. **Ràng buộc Quà tặng kèm (`chk_gift_physical_requires_variant`, `chk_gift_zero_price`):** Quà vật lý bắt buộc liên kết tới `product_variants` để trừ kho; dòng quà tặng trong `order_items` bắt buộc có `unit_price = 0`.
3. **Bảo hành & Bao test theo Serial + Shot (`inventory_units`):** Lưu dấu `first_owner_customer_id`, `test_swap_end_at` (15 hoặc 30 ngày), `shutter_count_initial` và `max_warranty_shots` (`100.000` Crop / `200.000` Full-Frame).
4. **Phiếu Tiếp nhận Sửa chữa (`service_tickets`):** Kê khai danh mục phụ kiện bàn giao qua `received_accessories_json`, lý do từ chối bảo hành và mốc lưu kho 30 ngày (`storage_deadline_at`).
5. **Thu cũ Đổi mới (`trade_in_requests`):** Lưu tỷ lệ khấu trừ (`0.15` cho máy mua tại shop, `0.20` mua nơi khác) và liên kết `target_order_id` nếu cấn trừ nâng đời.

---

## 3. Luồng Giao dịch Đặt hàng Nguyên tử & Máy trạng thái (v1 Production)

1. Khi gọi `create_order(...)` trong `shop_camera/services/orders.py`:
   - Mở một kết nối duy nhất từ `psycopg_pool`.
   - Khóa từng dòng sản phẩm bằng `SELECT ... FOR UPDATE` để tránh deadlock và ngăn chặn đặt vượt tồn kho (đặc biệt với máy cũ `stock = 1`).
   - Trừ `stock`, khóa Serial từ `product_units` (`FOR UPDATE SKIP LOCKED`), chuyển sang `'reserved'` và đóng băng `unit_price` vào `order_items`.
2. Khi chuyển trạng thái `transition_order_status(...)`:
   - **`Hoàn tất`:** chuyển `product_units.status = 'sold'` và tự động tạo phiếu bảo hành trong `warranties`.
   - **`Đã huỷ`:** cộng trả lại `products.stock`, khôi phục `product_units.status = 'available'` và huỷ hiệu lực phiếu bảo hành nếu có.

---

## 4. Đặc tả REST API v1

Xem tương tác trực tiếp tại `/api/docs` hoặc đặc tả JSON tại `/api/v1/openapi.json`.

| Method | Endpoint | Xác thực | Mô tả |
|---|---|---|---|
| `GET` | `/api/v1/health` | Công khai | Kiểm tra kết nối PostgreSQL (`SELECT 1`) |
| `GET` | `/api/v1/products` | Công khai | Lọc & phân trang sản phẩm (`q`, `brand`, `category`, `mount`, `condition`) |
| `GET` | `/api/v1/products/<id>` | Công khai | Chi tiết sản phẩm, serial khả dụng & thiết bị khớp ngàm |
| `POST` | `/api/v1/products` | `X-API-Key` | Thêm thiết bị mới |
| `PUT` | `/api/v1/products/<id>` | `X-API-Key` | Cập nhật thiết bị |
| `DELETE` | `/api/v1/products/<id>` | `X-API-Key` | Xóa thiết bị (chặn nếu đã có trong đơn hàng) |
| `GET` | `/api/v1/compare?ids=1,2` | Công khai | So sánh tối đa 3 thiết bị |
| `POST` | `/api/v1/orders` | Công khai | Tạo đơn hàng mới (JSON payload) |
| `GET` | `/api/v1/orders/<order_code>` | Công khai | Tra cứu chi tiết đơn hàng |
| `PATCH` | `/api/v1/orders/<id>/status` | `X-API-Key` | Chuyển trạng thái đơn hàng theo State Machine |
| `GET` | `/api/v1/warranties/lookup?q=...` | Công khai | Tra cứu bảo hành theo Serial / Mã phiếu / SĐT |
