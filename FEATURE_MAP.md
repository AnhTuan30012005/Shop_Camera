# Bản Đồ Tính Năng & Tra Cứu Vấn Đáp (Oral-Defense Feature Map)

Tài liệu giúp **sinh viên tra cứu trong dưới 3 giây** khi giảng viên hỏi *"Chức năng X nằm ở file/hàm nào? CSDL lưu ở bảng nào?"* trong buổi bảo vệ đồ án môn **Phần mềm Mã nguồn mở (HUSC)**.

---

## 1. Bảng Tra Cứu Nhanh 12 Nhóm Chức Năng (3-Point Lookup)

| Mã | Chức năng | Route (Controller) | Service (Nghiệp vụ & SQL) | Template / Bảng PostgreSQL |
|---|---|---|---|---|
| **UC01** | Duyệt, lọc đa tiêu chí (hãng, danh mục, ngàm, nguồn hàng `origin_type`, có video `has_video=1`, giá, sắp xếp) & phân trang cửa sổ | `GET /`, `GET /products` → `shop_camera/routes/shop.py :: product_list()` | `shop_camera/services/catalog.py :: search_products()` | `templates/products.html`<br>Bảng `products`, `brands`, `categories` |
| **UC02** | Tìm kiếm tức thì (Instant Search) có ảnh thumbnail | `GET /api/v1/products/instant` → `shop_camera/routes/api.py :: api_instant_search()` | `shop_camera/services/catalog.py :: search_products(page=1, per_page=6)` | `templates/base.html` (JS fetch debounced 220ms) |
| **UC03** | Chi tiết thiết bị: biến thể Body/Kit/Ngàm/Skin, Giá Liên hệ `0đ`, Quà tặng, Gallery nhiều góc, Click-to-Play Video YouTube, Bao test `15/30` ngày | `GET /products/<id>?variant_id=` → `shop_camera/routes/shop.py :: product_detail()` | `shop_camera/services/catalog.py :: get_product_detail()` & `get_compatible_products()` | `templates/product_detail.html`, `youtube_embed_url()`, `product_img_url()`<br>Bảng `products`, `product_variants`, `product_units`, `product_images` |
| **UC04** | Gửi đánh giá sản phẩm (Reviews 1–5 sao) | `POST /products/<id>/reviews` → `shop_camera/routes/shop.py :: submit_review()` | `shop_camera/services/catalog.py :: add_product_review()` | `templates/product_detail.html` (Tab Đánh giá)<br>Bảng `product_reviews` |
| **UC05** | So sánh tối đa 3 thiết bị cạnh nhau | `POST /compare/toggle/<id>`, `GET /compare` → `shop_camera/routes/shop.py :: toggle_compare()`, `compare_page()` | `shop_camera/services/catalog.py :: get_compare_products()` | `templates/compare.html` (`session['compare_ids']`) |
| **UC06** | Giỏ hàng hỗ trợ biến thể (`product_id:variant_id`), chặn hàng `is_contact_only`, cảnh báo lệch ngàm | `POST /cart/add/<id>`, `POST /cart/update/<cart_key>/<action>`, `GET /cart` → `shop_camera/routes/shop.py` | `shop_camera/services/cart.py :: parse_cart_key()`, `get_cart_details()`, `check_mount_compatibility()` | `templates/cart.html` (`session['cart']`) |
| **UC07** | Đặt hàng nguyên tử (Transaction `FOR UPDATE`, trừ kho biến thể/sản phẩm, giữ Serial, đóng băng giá) | `GET/POST /checkout`, `GET /orders/<code>` → `shop_camera/routes/shop.py :: checkout()`, `order_confirmation()` | `shop_camera/services/orders.py :: create_order()`, `get_order_detail()` | `templates/checkout.html`, `order_success.html`<br>Bảng `orders`, `order_items`, `order_status_history` |
| **UC08** | Tra cứu Bảo hành Điện tử & Đặt lịch Sửa chữa / Vệ sinh cảm biến RMA | `GET /warranty`, `POST /warranty/ticket` → `shop_camera/routes/shop.py :: warranty_lookup()`, `book_service_ticket()` | `shop_camera/services/warranty.py :: lookup_warranties()`, `lookup_service_tickets()`, `create_service_ticket()` | `templates/warranty.html` (2 tabs)<br>Bảng `warranties`, `warranty_service_tickets` |
| **UC09** | Quản trị Đơn hàng & Cấp phát Serial Number thực tế (`Chờ xác nhận` → `Hoàn tất` sinh phiếu BH) | `GET/POST /admin/orders/<id>`, `POST /admin/orders/<id>/assign-serial` → `shop_camera/routes/admin.py :: order_detail()`, `assign_serial()` | `shop_camera/services/orders.py :: transition_order_status()`, `assign_order_item_serial()` | `templates/admin/orders.html`, `admin/order_detail.html` |
| **UC10** | Quản trị Sản phẩm, Biến thể (`variants`), Serial máy cũ (`units`), Quà tặng & Bảo vệ xóa | `GET/POST /admin/products/*` → `shop_camera/routes/admin.py :: add_product()`, `edit_product()`, `add_variant()`, `add_unit()` | `shop_camera/services/admin.py :: create_product()`, `update_product()`, `add_product_variant()`, `add_product_unit()`, `delete_product()` | `templates/admin/products.html`, `admin/product_form.html` |
| **UC11** | Quản trị Phiếu kỹ thuật RMA (Cập nhật tiến độ, shutter count, phụ kiện, chi phí) | `GET /admin/tickets`, `POST /admin/tickets/<id>` → `shop_camera/routes/admin.py :: tickets()`, `update_ticket()` | `shop_camera/services/warranty.py :: list_service_tickets()`, `update_service_ticket()` | `templates/admin/tickets.html` |
| **UC12** | REST API v1 + OpenAPI/Swagger UI + Bảo mật CSRF & API Key | `/api/v1/*`, `/api/docs` → `shop_camera/routes/api.py` (`api_bp`) | Xác thực qua `@api_key_required` (`X-API-Key`), JSON errors ở `shop_camera/__init__.py` | `templates/api_docs.html`, `openapi_spec()` |

---

## 2. Câu Hỏi Vấn Đáp Thường Gặp & Trả Lời Chuẩn (Cheat Sheet 3 Giây)

1. **"Kết nối PostgreSQL và chống SQL Injection làm ở đâu? Có dùng ORM không?"**
   - Không dùng ORM (đúng chuẩn raw SQL bằng `psycopg` v3 + `psycopg_pool`).
   - Pool kết nối & helpers ở `shop_camera/db.py` (`init_db_pool`, `get_conn`, `fetch_one`, `fetch_all`, `execute_sql`). Toàn bộ truy vấn dùng placeholder `%s` (parameterized queries) nên chặn SQL Injection.

2. **"Khi 2 khách đặt cùng lúc chiếc máy cũ cuối cùng thì xử lý tranh chấp thế nào?"**
   - Trong `shop_camera/services/orders.py :: create_order()`, toàn bộ quy trình nằm trong `with get_conn() as conn:` với câu lệnh `SELECT ... FROM products WHERE id = %s FOR UPDATE` (và `product_variants` `FOR UPDATE`) để khóa dòng bi quan, trừ kho nguyên tử; lỗi bất kỳ sẽ tự động rollback toàn bộ đơn.

3. **"Biến thể Kit/Ngàm và giỏ hàng lưu thế nào? Tại sao không bị lỗi khi mua cùng Body và Kit của 1 mã sản phẩm?"**
   - Trong `shop_camera/services/cart.py :: make_cart_key()`, session lưu khóa dạng `"product_id:variant_id"` (hoặc `"product_id"`). Giá và tồn kho ưu tiên đọc từ bảng `product_variants` nếu có `variant_id`, và cảnh báo lệch ngàm đọc `mount_code` của biến thể trước `products.mount_type`.

4. **"Sản phẩm `0đ` (ví dụ Ricoh GR IV Monochrome) có đặt mua nhầm được không?"**
   - Chặn ở 3 lớp: Giao diện `product_detail.html` ẩn nút Mua thay bằng Hotline; Route `POST /cart/add/<id>` chặn thêm giỏ; Tầng Service `create_order()` kiểm tra `is_contact_only` và `price <= 0` để từ chối giao dịch trực tiếp.

5. **"Cơ chế bảo vệ CSRF hoạt động ra sao?"**
   - Khởi tạo `CSRFProtect(app)` và `csrf.exempt(api_bp)` trong `shop_camera/__init__.py`. Mọi form HTML POST đều nhúng `csrf_token()`; các endpoint JSON `/api/v1/*` miễn CSRF nhưng các endpoint ghi (POST/PUT/PATCH/DELETE) yêu cầu header `X-API-Key`.

6. **"Quy trình Git làm việc nhóm/cá nhân cho đồ án này?"**
   - Phát triển từng tính năng trên nhánh riêng (`feat/course-alignment`, `feat/camera-business-features`, `feat/retail-ui-redesign`, `feat/defense-kit-and-tests`, `feat/catalog-media-and-retail-polish`, `feat/dslrdanang-catalog-sync`), kiểm tra `ruff check .` và `pytest` trước khi gộp `git merge --no-ff` vào `main`.
