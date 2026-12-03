# Tài Liệu Hướng Dẫn Người Dùng (User Guide)

Tài liệu này hướng dẫn cách sử dụng toàn bộ chức năng của hệ thống **Shop_Camera** dành cho **Khách mua hàng** và **Quản trị viên Cửa hàng**.

---

## Phần A. Dành cho Khách Mua Hàng

### 1. Tìm kiếm tức thì & Lọc thiết bị máy ảnh (`/`, `/products`)
- **Tìm kiếm nhanh trên Header:** Gõ từ khóa (VD: `Sony`, `Canon`, `Laowa`, `A7M4`) vào ô tìm kiếm trên thanh đỏ, danh sách gợi ý trực tiếp hiển thị tên máy, ngàm và giá bán.
- **Bộ lọc kỹ thuật (`/products`):** Hỗ trợ lọc kết hợp theo:
  - **Danh mục nhanh / Danh mục:** Body Máy Ảnh, Ống Kính (Lens), Combo Kit, Phụ Kiện, Drone / Action Cam.
  - **Thương hiệu:** Sony, Canon, Fujifilm, Nikon, Laowa, Ricoh, DJI, Sigma...
  - **Ngàm ống kính (Mount):** `Sony E`, `Canon RF`, `Canon RF-S`, `Fujifilm X`, `Nikon Z`, `Leica M`, `Universal`.
  - **Nguồn hàng:** Chính hãng Mới (bao test 15 ngày), Nhập khẩu / Xách tay Mới, Máy Cũ Kiểm định (bao test 30 ngày · kiểm định 100k–200k shot).
  - **Phân khúc giá & Sắp xếp:** Dưới 15tr / 15–40tr / Trên 40tr; mới cập nhật hoặc giá tăng/giảm.
- Các bộ lọc đang bật hiển thị dưới dạng **Filter Chips** ngay phía trên lưới sản phẩm để bấm `×` gỡ từng điều kiện.

### 2. Chi tiết sản phẩm, Chọn biến thể Body/Kit/Ngàm & Đánh giá (`/products/<id>`)
- **Chọn biến thể (`Body / Kit / Ngàm / Skin`):** Bấm các thẻ cấu hình ngay dưới giá bán để đổi giá, SKU và tồn kho theo đúng ngàm hoặc gói ống kính kit.
- **Quà tặng kèm theo:** Hiển thị hộp ưu đãi kèm trị giá quà tặng (túi, thẻ nhớ, dán cường lực, vệ sinh miễn phí...).
- **Sản phẩm giá Liên hệ đặt trước (`0đ`):** Ví dụ *Ricoh GR IV Monochrome* sẽ khóa nút đặt mua trực tuyến và hiển thị nút liên hệ hotline đặt trước.
- **Danh sách Serial máy cũ & Tabs chi tiết:** Xem từng Serial sẵn kho cùng số shot (`Shutter Count`), đối chiếu thông số kỹ thuật, đọc/gửi đánh giá khách hàng (1–5 sao) và xem thiết bị cùng ngàm tương thích.

### 3. So sánh tối đa 3 thiết bị (`/compare`)
- Bấm biểu tượng so sánh trên tối đa 3 sản phẩm để xem bảng đối chiếu thông số cảm biến, ngàm, tình trạng và thời hạn bao test cạnh nhau.

### 4. Giỏ hàng & Đặt hàng (`/cart`, `/checkout`)
- Giỏ hàng quản lý theo từng cặp **sản phẩm + biến thể** (`product_id:variant_id`).
- **Cảnh báo lệch ngàm tự động:** Nếu giỏ hàng có đồng thời Body và Lens khác hệ ngàm (kể cả ngàm của biến thể), cảnh báo màu vàng sẽ xuất hiện.
- **Giao hàng & Thanh toán (`/checkout`):** Miễn phí ship cho đơn từ **5.000.000 đ** (dưới 5tr phí bảo hiểm **35.000 đ**) hoặc nhận test máy miễn phí tại shop; đơn từ **15.000.000 đ** hiển thị mức đặt cọc tham khảo 10%.

### 5. Tra cứu Bảo hành Điện tử & Đặt lịch Sửa chữa RMA (`/warranty`)
- **Tab 1 — Tra cứu Bảo hành & Phiếu RMA:** Nhập **Số Serial** (VD: `SN-A7M4-DEMO99`), **Mã BH** (`BH-2026-0001`), **Mã RMA** (`RMA-2026001`) hoặc **Số điện thoại** để xem hạn bảo hành (số ngày còn lại) và tiến độ sửa chữa/vệ sinh.
- **Tab 2 — Đặt lịch Sửa chữa / Vệ sinh Máy ảnh:** Điền thông tin khách hàng, thiết bị, Serial, loại dịch vụ và mô tả lỗi để nhận mã phiếu RMA tự động.

---

## Phần B. Dành cho Quản Trị Viên (`/admin`)

### 1. Đăng nhập & Dashboard (`/admin/login`, `/admin/dashboard`)
- Truy cập nút **Admin** trên thanh điều hướng và đăng nhập bằng tài khoản cấu hình trong `.env` (`ADMIN_USERNAME` / `ADMIN_PASSWORD`).
- Dashboard thống kê trực tiếp từ PostgreSQL: số sản phẩm, đơn chờ xác nhận, doanh thu tháng (chỉ tính đơn `Hoàn tất`), hàng sắp hết kho ($\le 2$), số phiếu RMA đang mở và biểu đồ doanh thu 7 ngày.

### 2. Quản lý Sản phẩm, Biến thể & Serial (`/admin/products`)
- Tạo/sửa sản phẩm kèm chọn `origin_type`, số ngày bao test (`test_days`), cờ hàng Liên hệ (`is_contact_only`), danh sách quà tặng (`gifts_json`) và thông số kỹ thuật (`specs`).
- Trong màn hình **Sửa sản phẩm**, bổ sung **Biến thể (Body/Kit/Ngàm)** và **Serial máy cũ kèm Shutter Count**.

### 3. Xử lý Đơn hàng & Cấp phát Serial (`/admin/orders/<id>`)
- Gán hoặc cập nhật **Serial Number xuất kho** trực tiếp trên từng dòng sản phẩm của đơn hàng (`UC09`).
- Chuyển trạng thái theo máy trạng thái hợp lệ: `Chờ xác nhận` → `Đã giữ máy` → `Đang giao` → `Hoàn tất` (tự động xuất phiếu bảo hành điện tử) hoặc `Đã huỷ` (hoàn lại tồn kho & giải phóng Serial).

### 4. Quản lý Phiếu Kỹ thuật RMA (`/admin/tickets`)
- Lọc phiếu theo trạng thái (`pending`, `inspecting`, `repairing`, `ready_for_pickup`, `completed`, `rejected`), cập nhật chi phí dự kiến, shutter count thực tế, phụ kiện kèm theo và ghi chú kỹ thuật.
