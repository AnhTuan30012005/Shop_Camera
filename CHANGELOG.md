# Changelog

Mọi thay đổi đáng chú ý của dự án **Shop_Camera** được ghi nhận theo quy ước Keep a Changelog và chuẩn Semantic Versioning.

## [1.2.0] - 2026-12-03

### Added
- **Đồng bộ danh mục đầy đủ 980 thiết bị từ `dslrdanang.vn` (`shop_camera/data/dslrdanang_catalog.json.gz`):** Nâng tổng kho lên **995 sản phẩm**, **17 danh mục phân loại**, **20 thương hiệu**, **1.361 biến thể**, **4.148 ảnh gallery** và **507 link Video YouTube đánh giá thực tế (`video_url`)**.
- **Trình phát Video Click-to-Play & Đổi ảnh Gallery tương tác:** Helper `youtube_embed_url()` an toàn trên `products.video_url`, nút phát video theo chuẩn `ui-ux-pro-max` (không tự chạy gây lag), và bộ nút chọn góc ảnh `product_images`.
- **Bộ lọc `has_video=1` & Phân trang cửa sổ thông minh:** Lọc riêng các thiết bị có Video Review, hiển thị số lượng từng danh mục/hãng và phân trang rút gọn cho hơn 60 trang.

## [1.1.0] - 2026-12-03

### Added
- **Biến thể sản phẩm (`product_variants`):** Hỗ trợ chọn Body Only / Bộ Kit / Ngàm ống kính (`Sony E`, `Canon RF`, `Canon RF-S`, `Fujifilm X`, `Nikon Z`) / Skin 3M ngay trên trang chi tiết sản phẩm và phân biệt dòng giỏ hàng theo khóa `product_id:variant_id`.
- **Hàng đặt trước giá Liên hệ (`is_contact_only = TRUE`, `0đ`):** Khóa nút đặt mua trực tiếp ở tầng giao diện, route và `create_order()` (ví dụ *Ricoh GR IV Monochrome Edition*).
- **Chính sách Nguồn hàng & Quà tặng (`origin_type`, `test_days`, `gifts_json`, `highlights_json`):** Bao test 15 ngày (chính hãng mới) / 30 ngày · kiểm định 100k–200k shot (máy cũ / nhập khẩu).
- **Đánh giá sản phẩm (`product_reviews`) & Đặt lịch sửa chữa / vệ sinh RMA (`warranty_service_tickets`):** Khách hàng có thể gửi đánh giá, tra cứu tiến độ phiếu RMA (`RMA-2026001`) hoặc đặt lịch mới.
- **Cổng Quản trị nâng cấp:** Quản lý phiếu RMA (`/admin/tickets`), gán Serial xuất kho từng dòng đơn hàng (`/admin/orders/<id>/assign-serial`), thêm biến thể & quà tặng.
- **REST API v1 mở rộng:** `GET /api/v1/products/instant` cho thanh tìm kiếm tức thì và `POST/PATCH /api/v1/service-tickets`, kèm OpenAPI spec cập nhật.
- **Giao diện Retail Optics Studio (`static/css/storefront.css`):** Áp dụng token thiết kế hiện đại, filter chips có thể gỡ, tabs truy cập chuẩn ARIA và bảng cuộn đáp ứng thiết bị di động.
- **Tài liệu Vấn đáp (`FEATURE_MAP.md`):** Bảng tra cứu 3 điểm cho 12 nhóm chức năng và danh sách câu hỏi vấn đáp cuối kỳ.

### Fixed
- Bật bảo vệ `CSRFProtect` toàn cục trên form web (miễn trừ riêng Blueprint API `/api/v1/*`) và chuẩn hóa JSON error handlers `400/404/405/500`.
- Dọn các tệp schema thử nghiệm v2 dư thừa và hợp nhất nâng cấp idempotent vào `shop_camera/sql/schema.sql`.

## [1.0.0] - 2026-11-15

### Added
- Phát hành phiên bản nền tảng **Shop_Camera**: Flask SSR + Jinja2, Raw SQL PostgreSQL (`psycopg` v3 + `psycopg_pool`), giỏ hàng kiểm tra lệch ngàm, đặt hàng khóa bi quan `FOR UPDATE`, bảo hành điện tử theo Serial, trang quản trị Dashboard Chart.js và CI GitHub Actions + Render deploy.
