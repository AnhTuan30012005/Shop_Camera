# 📷 Shop_Camera — Hệ thống Quản lý & Bán hàng Máy ảnh, Ống kính Chuyên nghiệp

![CI Pipeline](https://github.com/AnhTuan30012005/Shop_Camera/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)
![PostgreSQL 16](https://img.shields.io/badge/Database-PostgreSQL-336791.svg)

> **Đồ án Cuối kỳ Học phần Phần mềm Mã nguồn mở** — Khoa Công nghệ Thông tin, Trường Đại học Khoa học, Đại học Huế (HUSC).

- **Bản chạy trực tuyến (Render Live Demo):** https://shop-camera-ll6c.onrender.com
- **Tài liệu API tương tác (Swagger UI):** https://shop-camera-ll6c.onrender.com/api/docs
- **Bản đồ ánh xạ chức năng → mã nguồn (dành cho tra cứu & bảo vệ):** [FEATURE_MAP.md](FEATURE_MAP.md)

**Shop_Camera** là ứng dụng web thương mại điện tử và REST API chuyên biệt cho cửa hàng kinh doanh máy ảnh, ống kính và phụ kiện nhiếp ảnh — hỗ trợ cả **hàng mới 100%** lẫn **hàng đã qua sử dụng (Used)** quản lý chi tiết theo từng **Số Serial**, **Số Shot (Shutter Count)**, kiểm tra **tương thích ngàm ống kính** và **bảo hành điện tử tự động**.

---

## ✨ Điểm nổi bật về Nghiệp vụ & Kiến trúc

- **PostgreSQL thuần (`psycopg` + `psycopg_pool`, không dùng ORM):** Sử dụng SQL tham số hóa (`%s`), JSONB lưu thông số kỹ thuật, `SELECT ... FOR UPDATE` chống đặt trùng máy cũ có `stock = 1`.
- **Kiểm tra Tương thích Ngàm (`mount_type`):** Tự động gợi ý Lens khớp ngàm với Body (Sony E, Canon RF, Fujifilm X, Nikon Z) và cảnh báo ngay tại Giỏ hàng nếu khách mua Body & Lens lệch ngàm.
- **Quản lý Máy cũ theo Serial & Shutter Count:** Gán Serial cụ thể (`product_units`) khi đặt hàng, hoàn trả Serial về `available` nếu đơn bị huỷ, chuyển sang `sold` khi đơn `Hoàn tất`.
- **Bảo hành Điện tử Tự động:** Tự sinh phiếu bảo hành vào bảng `warranties` khi đơn hàng chuyển sang trạng thái `Hoàn tất` kèm trang tra cứu công khai theo Serial / Mã phiếu / SĐT.
- **So sánh Thông số Kỹ thuật:** Đặt tối đa 3 thiết bị song song để đối chiếu cảm biến, ISO, chống rung, cân nặng.
- **REST API v1 & Swagger UI (`/api/docs`):** Đầy đủ endpoint JSON phục vụ tích hợp, bảo vệ API quản trị bằng header `X-API-Key`.
- **Đầy đủ tiêu chuẩn Mã nguồn mở:** `LICENSE` (MIT) + lập luận pháp lý, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, GitHub Actions CI + Coverage $\ge 60\%$, đóng gói `.whl`/`.tar.gz`, `Dockerfile`, `render.yaml`.

---

## 🚀 Cài đặt & Khởi chạy Nhanh

### Cách 1: Chạy trực tiếp với Python + PostgreSQL (Neon / Local)

```bash
git clone https://github.com/AnhTuan30012005/Shop_Camera.git
cd Shop_Camera

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env
# Mở .env và điền DATABASE_URL của PostgreSQL (Neon / Supabase / Local)
```

Khởi tạo bảng, nạp dữ liệu mẫu và chạy server:
```bash
python app.py
```

- **Trang bán hàng:** http://127.0.0.1:5000/
- **Tra cứu bảo hành:** http://127.0.0.1:5000/warranty
- **Tài liệu API (Swagger UI):** http://127.0.0.1:5000/api/docs
- **Khu vực Quản trị:** http://127.0.0.1:5000/admin (Mặc định trong `.env.example`: `admin` / `Admin@123`)

### Cách 2: Chạy nhanh bằng Docker Compose (kèm PostgreSQL 16)

```bash
docker compose up --build
```

---

## 🧪 Kiểm thử Tự động & Lint

```bash
ruff check .
pytest --cov=shop_camera --cov-report=term-missing --cov-fail-under=60
```

Nếu muốn chạy bài test tích hợp trên PostgreSQL thật:
```bash
# Đặt TEST_DATABASE_URL trước khi chạy pytest
pytest
```

---

## 📚 Tài liệu Dự án

- [Lập luận lựa chọn Giấy phép MIT](docs/LICENSE_RATIONALE.md)
- [Tài liệu Hướng dẫn Người dùng (User Guide)](docs/USER_GUIDE.md)
- [Tài liệu Kiến trúc & Phát triển (Developer Guide)](docs/DEVELOPER_GUIDE.md)
- [Hướng dẫn Đóng góp (Contributing)](CONTRIBUTING.md)
- [Bộ Quy tắc Ứng xử (Code of Conduct)](CODE_OF_CONDUCT.md)
- [Chính sách Bảo mật (Security)](SECURITY.md)

---

## 📄 Giấy phép

Phát hành theo giấy phép **MIT License** — xem chi tiết trong [LICENSE](LICENSE).
