# Tài Liệu Hướng Dẫn Người Dùng (User Guide)

Tài liệu này hướng dẫn cách sử dụng toàn bộ chức năng của hệ thống **Shop_Camera** dành cho **Khách mua hàng** và **Quản trị viên Cửa hàng**.

---

## Phần A. Dành cho Khách Mua Hàng

### 1. Duyệt & Lọc thiết bị máy ảnh (`/products`)
- Tại trang chủ, sử dụng thanh lọc để tìm đúng thiết bị theo:
  - **Từ khóa:** Tên máy, mã SKU hoặc tên hãng (VD: `Sony`, `A7 IV`).
  - **Danh mục:** Body Máy Ảnh, Ống Kính (Lens), Combo Kit, Phụ Kiện.
  - **Hãng sản xuất:** Sony, Canon, Fujifilm, Nikon, Sigma, Peak Design.
  - **Ngàm ống kính (Mount):** `Sony E`, `Canon RF`, `Fujifilm X`, `Nikon Z`, `Universal`.
  - **Tình trạng:** Mới 100% hoặc Hàng cũ (Used).
  - **Sắp xếp:** Mới nhất, Giá tăng dần, Giá giảm dần.

### 2. Xem chi tiết & Kiểm tra Tương thích Ngàm (`/products/<id>`)
- Bấm vào tên máy để xem thông số kỹ thuật (cảm biến, dải ISO, quay video, chống rung, khối lượng).
- Đối với **máy cũ (Used)**, hệ thống hiển thị công khai danh sách từng chiếc sẵn có kèm **Số Serial**, **Số Shot đã chụp (Shutter Count)** và **mô tả ngoại hình**.
- Kéo xuống mục **"Ống kính & Phụ kiện khớp ngàm"** (hoặc "Thân máy tương thích ngàm") để chọn thiết bị ghép bộ không sợ nhầm ngàm.

### 3. So sánh tối đa 3 thiết bị (`/compare`)
- Bấm biểu tượng đối chiếu (<kbd>So sánh</kbd>) trên tối đa 3 sản phẩm bất kỳ.
- Truy cập mục **So sánh** trên thanh menu để đối chiếu từng thông số cạnh nhau trên cùng 1 bảng.

### 4. Giỏ hàng & Đặt hàng (`/cart`, `/checkout`)
- Khi thêm vào giỏ hàng, hệ thống tự động giới hạn số lượng không vượt quá tồn kho thực tế (máy cũ mỗi Serial chỉ có 1 chiếc).
- **Cảnh báo lệch ngàm:** Nếu trong giỏ hàng vừa có Body ngàm `Sony E` vừa có Lens ngàm `Canon RF`, hệ thống sẽ hiện cảnh báo màu vàng để bạn kiểm tra lại trước khi thanh toán.
- Tại trang **Đặt hàng (`/checkout`)**:
  - Chọn **Giao hàng tận nơi** (Miễn phí ship cho đơn từ **5.000.000 đ**, dưới 5tr phí bảo hiểm **35.000 đ**) hoặc **Nhận & test máy trực tiếp tại cửa hàng** (Miễn phí).
  - Đơn hàng giá trị cao từ **15.000.000 đ** trở lên hoặc chọn hình thức giữ máy sẽ hiển thị mức cọc tham khảo 10%.
  - Sau khi xác nhận, hệ thống cấp **Mã đơn hàng** (VD: `CAM-20261203-XXXXXX`).

### 5. Tra cứu Bảo hành Điện tử (`/warranty`)
- Truy cập mục **Tra cứu Bảo hành** trên thanh menu.
- Nhập **Số Serial thiết bị**, **Mã phiếu bảo hành** (`BH-2026-0001`), hoặc **Số điện thoại đặt hàng** để xem ngày mua, ngày hết hạn và số ngày bảo hành còn lại.

---

## Phần B. Dành cho Quản Trị Viên (`/admin`)

### 1. Đăng nhập Khu vực Quản trị (`/admin/login`)
- Nhấn nút **Quản trị** ở góc phải thanh điều hướng.
- Nhập tài khoản quản trị được cấu hình trong tệp `.env` (`ADMIN_USERNAME` / `ADMIN_PASSWORD`).

### 2. Tổng quan Dashboard (`/admin/dashboard`)
- Xem nhanh 4 chỉ số thực tế từ PostgreSQL: Tổng thiết bị đang bán, Đơn chờ xác nhận, Doanh thu tháng (chỉ tính đơn `Hoàn tất`), Cảnh báo hàng tồn kho $\le 2$.
- Theo dõi biểu đồ doanh thu 7 ngày gần nhất và 5 đơn hàng mới nhất.

### 3. Quản lý Thiết bị & Nhập Serial Máy cũ (`/admin/products`)
- Thêm mới thiết bị kèm thông số kỹ thuật JSON và ảnh sản phẩm.
- Khi sửa một thiết bị, sử dụng khung **Thêm số Serial mới** ở cột bên phải để nhập thêm từng chiếc máy cụ thể kèm số Shot; hệ thống tự động cộng `+1` vào tồn kho.
- Để bảo toàn dữ liệu lịch sử đơn hàng, hệ thống chặn xóa các sản phẩm đã từng xuất hiện trong đơn hàng.

### 4. Xử lý Đơn hàng theo Máy trạng thái (`/admin/orders/<id>`)
- Luồng trạng thái hợp lệ:
  - `Chờ xác nhận` → `Đã giữ máy` / `Đang giao` / `Đã huỷ`
  - `Đã giữ máy` → `Đang giao` / `Hoàn tất` / `Đã huỷ`
  - `Đang giao` → `Hoàn tất` / `Đã huỷ`
- Khi chuyển sang **`Hoàn tất`**: Hệ thống tự động đánh dấu Serial là `sold` và **tạo phiếu bảo hành điện tử** cho khách.
- Khi chuyển sang **`Đã huỷ`**: Hệ thống tự động **hoàn lại tồn kho** và mở khóa Serial về trạng thái `available`.
