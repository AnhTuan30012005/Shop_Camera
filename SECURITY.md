# Chính Sách Bảo Mật (Security Policy)

## Các phiên bản được hỗ trợ

| Phiên bản | Trạng thái hỗ trợ |
|---|---|
| `1.x` (`main`) | ✅ Đang hỗ trợ và vá lỗi bảo mật |
| `< 1.0` | ❌ Không còn hỗ trợ |

## Các biện pháp bảo mật đã áp dụng trong Shop_Camera

1. **Phòng chống SQL Injection:** Toàn bộ truy vấn PostgreSQL sử dụng tham số hóa (`%s`) của thư viện `psycopg`, không nối chuỗi đầu vào người dùng vào câu lệnh SQL.
2. **Bảo vệ CSRF:** Mọi biểu mẫu web sử dụng `Flask-WTF` kèm CSRF token xác thực tự động.
3. **Bảo vệ quyền Quản trị & API ghi dữ liệu:**
   - Khu vực `/admin` yêu cầu đăng nhập và kiểm tra phiên quản trị (`password_hash` băm bằng `werkzeug.security`).
   - Các endpoint thay đổi dữ liệu của REST API (`POST/PUT/PATCH/DELETE` quản trị) yêu cầu header `X-API-Key` khớp với `ADMIN_API_KEY`.
4. **Kiểm soát tệp tải lên:** Giới hạn định dạng ảnh (`.jpg`, `.jpeg`, `.png`, `.webp`), kích thước tối đa 2MB và đổi tên file bằng UUID ngẫu nhiên để ngăn chặn Path Traversal.
5. **Quản lý thông tin nhạy cảm:** Không lưu chuỗi `DATABASE_URL`, `SECRET_KEY`, mật khẩu hoặc `ADMIN_API_KEY` trong mã nguồn Git; mọi bí mật nạp qua biến môi trường hoặc `.env`.

## Báo cáo lỗ hổng bảo mật

Nếu phát hiện lỗ hổng bảo mật trong dự án, **vui lòng không mở GitHub Issue công khai** mà gửi báo cáo riêng tư tới người duy trì dự án thông qua mục **GitHub Security Advisories** ("Report a vulnerability") trong tab Security của repository.

Báo cáo nên kèm theo:
- Mô tả ngắn gọn loại lỗ hổng và đường dẫn bị ảnh hưởng.
- Các bước tái hiện (PoC) và tác động dự kiến.

Chúng tôi cam kết phản hồi trong vòng 48 giờ và phát hành bản vá sớm nhất có thể.
