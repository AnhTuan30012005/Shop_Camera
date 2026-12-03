## Mô tả thay đổi
<!-- Mô tả ngắn gọn tính năng hoặc lỗi đã xử lý trong PR này -->

## Loại thay đổi
- [ ] Tính năng mới (`feat`)
- [ ] Sửa lỗi (`fix`)
- [ ] Kiểm thử tự động (`test`)
- [ ] Tài liệu / Cấu hình (`docs` / `chore`)

## Danh sách kiểm tra trước khi Merge (Checklist)
- [ ] Mã nguồn chạy đúng với PostgreSQL (`psycopg` tham số hóa `%s`, không SQL Injection)
- [ ] Kiểm tra nghiệp vụ: tồn kho, giá đóng băng, state machine đơn hàng / tương thích ngàm hoạt động đúng
- [ ] Đã chạy `ruff check .` không còn lỗi lint
- [ ] Đã chạy `pytest --cov=shop_camera --cov-fail-under=60` pass toàn bộ
- [ ] Đã tự review diff hoặc có review nhận xét trước khi gộp vào `main`
