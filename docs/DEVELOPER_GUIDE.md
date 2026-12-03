# Tài Liệu Phát Triển (Developer Guide)

Tài liệu kỹ thuật dành cho lập trình viên bảo trì, mở rộng và đối chiếu mã nguồn **Shop_Camera**. Xem thêm bảng tra cứu nhanh 1-1 tại [FEATURE_MAP.md](../FEATURE_MAP.md).

---

## 1. Kiến trúc Tổng thể

Ứng dụng tuân thủ mô hình **Flask Application Factory** + **Blueprint** + **Service Layer** với **PostgreSQL thuần (`psycopg` v3 & `psycopg_pool`, không dùng ORM)**:

```text
Shop_Camera/
├── app.py                          # Entry point WSGI (Gunicorn / local run) + auto init DB
├── FEATURE_MAP.md                  # Bảng tra cứu 3 giây Chức năng <-> Route <-> Service <-> DB
├── pyproject.toml                  # PEP 621, ruff, pytest-cov (>= 60%)
├── Dockerfile / compose / render.yaml
├── shop_camera/
│   ├── __init__.py                 # create_app(), CSRFProtect, ensure_ascii=False, error handlers
│   ├── config.py                   # Biến môi trường & tham số giao hàng / đặt cọc
│   ├── db.py                       # ConnectionPool PostgreSQL, fetch_all / fetch_one / execute_sql
│   ├── forms.py                    # Flask-WTF Forms & Validator tiếng Việt
│   ├── seed.py                     # Khởi tạo tài khoản admin và dữ liệu máy ảnh mẫu
│   ├── sql/schema.sql              # DDL PostgreSQL chính thức (10 bảng)
│   ├── routes/                     # Tầng điều hướng HTTP SSR & REST API v1
│   ├── services/                   # Tầng nghiệp vụ & SQL tham số hóa (%s)
│   └── templates/                  # Giao diện Jinja2 + Bootstrap 5 + CSRF token
└── tests/                          # Bộ kiểm thử pytest (Services, Routes/API, Postgres Live)
```

---

## 2. Lược đồ Cơ sở dữ liệu PostgreSQL (`shop_camera/sql/schema.sql`)

```mermaid
erDiagram
    BRANDS ||--o{ PRODUCTS : "san_xuat"
    CATEGORIES ||--o{ PRODUCTS : "phan_loai"
    PRODUCTS ||--o{ PRODUCT_IMAGES : "hinh_anh"
    PRODUCTS ||--o{ PRODUCT_UNITS : "quan_ly_serial"
    ORDERS ||--|{ ORDER_ITEMS : "chi_tiet"
    PRODUCTS ||--o{ ORDER_ITEMS : "dat_mua"
    PRODUCT_UNITS ||--o| ORDER_ITEMS : "gan_serial"
    ORDERS ||--o{ ORDER_STATUS_HISTORY : "lich_su"
    ORDERS ||--o{ WARRANTIES : "bao_hanh"
    ORDER_ITEMS ||--o{ WARRANTIES : "kich_hoat"
```

### Danh sách 10 bảng hiện hành
1. `users`: Tài khoản quản trị viên / nhân viên (mật khẩu băm `werkzeug.security`).
2. `brands`, `categories`: Hãng sản xuất và danh mục thiết bị (`ON DELETE RESTRICT` chống xóa khi còn sản phẩm).
3. `products`: Sản phẩm (`sku`, `product_type`, `condition`, `condition_percent`, `mount_type`, `price`, `original_price`, `stock`, `warranty_months`, `specs` kiểu `JSONB`).
4. `product_images`, `product_units`: Ảnh phụ và Serial Number + Shutter Count từng thân máy/ống kính (`available` -> `reserved` -> `sold`).
5. `orders`, `order_items`, `order_status_history`: Đơn hàng, chi tiết đơn đóng băng `unit_price` + `serial_snapshot`, nhật ký chuyển trạng thái.
6. `warranties`: Phiếu bảo hành điện tử phát hành tự động khi đơn đạt `Hoàn tất`.

---

## 3. Luồng Giao dịch Đặt hàng Nguyên tử & Máy trạng thái

1. `create_order(...)` trong `shop_camera/services/orders.py`:
   - Mở 1 kết nối từ `psycopg_pool` (tự commit hoặc rollback trọn vẹn).
   - Khóa dòng sản phẩm bằng `SELECT ... FROM products WHERE id = %s FOR UPDATE` chống đặt trùng máy cũ (`stock = 1`).
   - Trừ `stock`, chọn Serial rảnh bằng `FOR UPDATE SKIP LOCKED` sang `'reserved'`, đóng băng `unit_price` và `serial_snapshot` vào `order_items`.
2. `transition_order_status(...)`:
   - **`Hoàn tất`:** chuyển `product_units.status = 'sold'` và tự động tạo phiếu bảo hành trong `warranties`.
   - **`Đã huỷ`:** cộng trả lại `products.stock`, khôi phục `product_units.status = 'available'` và chuyển `warranties.status = 'void'`.

---

## 4. Đặc tả REST API v1

Xem tương tác trực tiếp tại `/api/docs` hoặc đặc tả JSON tại `/api/v1/openapi.json` (JSON tiếng Việt giữ nguyên dấu nhờ `app.json.ensure_ascii = False`).

| Method | Endpoint | Xác thực | Mô tả |
|---|---|---|---|
| `GET` | `/api/v1/health` | Công khai | Kiểm tra kết nối PostgreSQL (`SELECT 1`) |
| `GET` | `/api/v1/brands` | Công khai | Danh sách hãng sản xuất |
| `GET` | `/api/v1/categories` | Công khai | Danh sách danh mục |
| `GET` | `/api/v1/products` | Công khai | Lọc & phân trang sản phẩm (`q`, `brand`, `category`, `mount`, `condition`) |
| `GET` | `/api/v1/products/<id>` | Công khai | Chi tiết sản phẩm, serial khả dụng & thiết bị khớp ngàm |
| `POST` | `/api/v1/products` | `X-API-Key` | Thêm thiết bị mới (`201` + header `Location`) |
| `PUT` | `/api/v1/products/<id>` | `X-API-Key` | Cập nhật thiết bị |
| `DELETE` | `/api/v1/products/<id>` | `X-API-Key` | Xóa thiết bị (chặn nếu đã có trong đơn hàng) |
| `GET` | `/api/v1/compare?ids=1,2` | Công khai | So sánh tối đa 3 thiết bị |
| `POST` | `/api/v1/orders` | Công khai | Tạo đơn hàng mới (`201` + header `Location`) |
| `GET` | `/api/v1/orders/<order_code>` | Công khai | Tra cứu chi tiết đơn hàng |
| `PATCH` | `/api/v1/orders/<id>/status` | `X-API-Key` | Chuyển trạng thái đơn hàng theo State Machine |
| `GET` | `/api/v1/warranties/lookup?q=...` | Công khai | Tra cứu bảo hành theo Serial / Mã phiếu / SĐT |
