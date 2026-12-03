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
│   ├── seed.py                     # Khởi tạo tài khoản admin & dữ liệu camera mẫu
│   ├── forms.py                    # Biểu mẫu Flask-WTF & trình kiểm tra hợp lệ
│   ├── sql/schema.sql              # DDL PostgreSQL thuần (10 bảng + index + constraints)
│   ├── services/                   # Tầng xử lý nghiệp vụ thuần (SQL tham số hóa %s)
│   │   ├── catalog.py              # Lọc đa tiêu chí, tương thích ngàm, so sánh specs
│   │   ├── cart.py                 # Định giá live từ DB, phí ship/cọc, cảnh báo lệch ngàm
│   │   ├── orders.py               # Transaction FOR UPDATE, gán Serial, State Machine
│   │   ├── warranty.py             # Tra cứu bảo hành điện tử theo Serial / SĐT
│   │   └── admin.py                # Auth, Dashboard metrics, CRUD & Pillow image check
│   ├── routes/                     # Tầng điều hướng HTTP
│   │   ├── shop.py                 # Giao diện khách hàng
│   │   ├── admin.py                # Giao diện quản trị (@admin_required)
│   │   └── api.py                  # REST API v1 (/api/v1/...) & Swagger UI (/api/docs)
│   └── templates/                  # Giao diện Jinja2 + Bootstrap 5
└── tests/                          # Bộ kiểm thử pytest (Unit, Route/API, Postgres Live)
```

---

## 2. Sơ đồ Thực thể Kết hợp (ERD — PostgreSQL)

```mermaid
erDiagram
    USERS ||--o{ ORDER_STATUS_HISTORY : logs
    BRANDS ||--o{ PRODUCTS : manufactures
    CATEGORIES ||--o{ PRODUCTS : groups
    PRODUCTS ||--o{ PRODUCT_IMAGES : has
    PRODUCTS ||--o{ PRODUCT_UNITS : tracks_serial
    PRODUCTS ||--o{ ORDER_ITEMS : ordered_in
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|{ ORDER_STATUS_HISTORY : tracks
    PRODUCT_UNITS ||--o| ORDER_ITEMS : assigned_to
    ORDERS ||--o{ WARRANTIES : generates
    ORDER_ITEMS ||--o| WARRANTIES : activates

    PRODUCTS {
        int id PK
        string sku UK
        string name
        string product_type
        string condition
        string mount_type
        int price
        int stock
        jsonb specs
    }
    PRODUCT_UNITS {
        int id PK
        int product_id FK
        string serial_number UK
        int shutter_count
        string status
    }
    ORDERS {
        int id PK
        string order_code UK
        string customer_name
        string phone
        string delivery_method
        int total_amount
        string status
    }
    WARRANTIES {
        int id PK
        string warranty_code UK
        string serial_number
        date start_date
        date end_date
        string status
    }
```

---

## 3. Luồng Giao dịch Đặt hàng Nguyên tử & Máy trạng thái

1. Khi gọi `create_order(...)` trong `shop_camera/services/orders.py`:
   - Mở một kết nối duy nhất từ `psycopg_pool`.
   - Khóa từng dòng sản phẩm theo thứ tự ID tăng dần bằng `SELECT ... FROM products WHERE id = %s FOR UPDATE` để tránh deadlock và ngăn chặn Race Condition (đặc biệt với máy cũ `stock = 1`).
   - Trừ `stock`, truy vấn `product_units WHERE status = 'available' LIMIT qty FOR UPDATE SKIP LOCKED`, chuyển unit sang `'reserved'` và ghi `serial_snapshot` + `unit_price` đóng băng vào `order_items`.
2. Khi chuyển trạng thái `transition_order_status(...)`:
   - Nếu chuyển thành **`Hoàn tất`**: chuyển `product_units.status = 'sold'` và tự động tạo phiếu bảo hành trong `warranties`.
   - Nếu chuyển thành **`Đã huỷ`**: cộng trả lại `products.stock`, khôi phục `product_units.status = 'available'` và huỷ hiệu lực phiếu bảo hành nếu có.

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

---

## 5. Triển khai Chạy thật lên Neon (PostgreSQL) + Render

1. **Tạo CSDL Neon:** Đăng ký miễn phí tại [neon.tech](https://neon.tech), tạo Project `shop_camera` và sao chép chuỗi `DATABASE_URL` (dạng `postgresql://...sslmode=require`).
2. **Triển khai Web Service trên Render:**
   - Kết nối kho mã GitHub `Shop_Camera` vào [render.com](https://render.com) (tự nhận cấu hình từ `render.yaml`).
   - Thêm các biến môi trường trong bảng **Environment**: `DATABASE_URL` (chuỗi Neon), `ADMIN_PASSWORD`, `SECRET_KEY`, `ADMIN_API_KEY`.
   - Khởi động xong, ứng dụng tự động khởi tạo bảng từ `schema.sql`, nạp dữ liệu mẫu và kiểm tra sức khỏe tại `/api/v1/health`.
