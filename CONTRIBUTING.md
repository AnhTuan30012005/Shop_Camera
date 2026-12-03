# Hướng Dẫn Đóng Góp (Contributing Guide)

Cảm ơn bạn đã quan tâm đóng góp cho dự án **Shop_Camera**! Để đảm bảo chất lượng mã nguồn, lịch sử Git sạch sẽ và pipeline CI luôn xanh, vui lòng tuân thủ quy trình dưới đây.

## 1. Quy trình làm việc với Git & Pull Request

Mọi thay đổi đều **bắt buộc** đi qua nhánh riêng (feature branch) và Pull Request, tuyệt đối không đẩy thẳng lên nhánh `main`:

1. Cập nhật nhánh `main` mới nhất:
   ```bash
   git checkout main
   git pull origin main
   ```
2. Tạo nhánh mới theo quy ước đặt tên:
   - `feat/<ten-tinh-nang>`: thêm tính năng mới (VD: `feat/warranty-lookup`)
   - `fix/<ten-loi>`: sửa lỗi (VD: `fix/cart-stock-check`)
   - `docs/<noi-dung>`: cập nhật tài liệu
   - `test/<pham-vi>`: bổ sung kiểm thử tự động
3. Viết code, bổ sung unit test và kiểm tra cục bộ trước khi commit.
4. Commit theo chuẩn **Conventional Commits**:
   - `feat: thêm API lọc ống kính theo ngàm`
   - `fix: chặn oversell máy cũ khi đặt đồng thời`
   - `test: bổ sung test coverage cho state machine đơn hàng`
   - `docs: cập nhật hướng dẫn deploy Render`
5. Đẩy nhánh lên GitHub và tạo **Pull Request (PR)** theo mẫu có sẵn. Mỗi PR cần vượt qua toàn bộ bước kiểm tra của CI và có ít nhất 1 lượt review trước khi gộp vào `main`.

## 2. Yêu cầu chất lượng mã nguồn

- **Kiểm tra style (Linting):**
  ```bash
  ruff check .
  ```
- **Kiểm thử tự động & Độ bao phủ (Coverage ≥ 60%):**
  ```bash
  pytest --cov=shop_camera --cov-report=term-missing --cov-fail-under=60
  ```
- **Quy tắc PostgreSQL:**
  - Chỉ sử dụng truy vấn tham số hóa (`%s`) thông qua `psycopg`, tuyệt đối không nối chuỗi SQL trực tiếp.
  - Mọi thao tác thay đổi tồn kho/đơn hàng phải nằm trong transaction an toàn (`FOR UPDATE`).

## 3. Quy tắc ứng xử

Vui lòng đọc và tuân thủ [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) trong suốt quá trình trao đổi và review.
