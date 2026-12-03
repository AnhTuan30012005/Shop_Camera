# Lập Luận Lựa Chọn Giấy Phép Mã Nguồn Mở (LICENSE Rationale)

Dự án **Shop_Camera** sử dụng giấy phép **MIT License** (xem toàn văn tại [LICENSE](../LICENSE)). Tài liệu này trình bày lý do kỹ thuật và pháp lý cho việc lựa chọn giấy phép MIT thay cho các giấy phép phổ biến khác.

---

## 1. Bối cảnh và Mục tiêu của Dự án

**Shop_Camera** là một ứng dụng web Python (Flask + PostgreSQL thuần) được phát triển trong khuôn khổ học phần **Phần mềm Mã nguồn mở** nhằm:
1. Cung cấp một mã nguồn tham khảo sạch sẽ về kết nối PostgreSQL không dùng ORM (`psycopg`), xử lý giao dịch nguyên tử (`FOR UPDATE`), máy trạng thái đơn hàng và REST API.
2. Cho phép sinh viên, giảng viên và các nhà phát triển cửa hàng nhỏ tự do tải về, tùy chỉnh, mở rộng hoặc tích hợp vào các hệ thống bán hàng thực tế mà không gặp rào cản pháp lý phức tạp.

---

## 2. So sánh MIT với Apache 2.0 và GNU GPLv3

| Tiêu chí | MIT License (Đã chọn) | Apache License 2.0 | GNU GPLv3 |
|---|---|---|---|
| **Tính chất bản quyền** | Cho phép rộng rãi (Permissive) | Cho phép rộng rãi (Permissive) | Lây nhiễm mạnh (Strong Copyleft) |
| **Cho phép đóng gói thương mại (Closed-source)** | ✅ Có | ✅ Có | ❌ Không (mã phái sinh buộc phải mở nguồn theo GPLv3) |
| **Độ dài & độ phức tạp văn bản** | Rất ngắn (~170 từ), dễ đọc hiểu | Dài hơn, kèm điều khoản bằng sáng chế | Rất dài, nhiều điều khoản ràng buộc |
| **Điều khoản bằng sáng chế (Patent Grant)** | Không nêu tường minh | ✅ Cấp phép bằng sáng chế rõ ràng | ✅ Có |
| **Yêu cầu khi tái sử dụng** | Giữ lại thông báo bản quyền & văn bản MIT | Giữ bản quyền, NOTICE, ghi chú thay đổi file | Mở toàn bộ mã nguồn sản phẩm kết hợp |

---

## 3. Lý do chọn MIT License cho Shop_Camera

1. **Tối ưu cho chia sẻ học thuật và khởi nghiệp nhỏ:** Một bạn sinh viên hoặc một cửa hàng máy ảnh nhỏ có thể lấy module quản lý giỏ hàng, máy trạng thái đơn hàng hoặc kiểm tra ngàm từ dự án để đưa vào sản phẩm riêng của họ mà chỉ cần giữ lại 1 dòng thông báo bản quyền gốc.
2. **Tránh hiệu ứng "lây nhiễm" (Copyleft) của GPLv3:** Nếu chọn GPLv3, bất kỳ ứng dụng thương mại nào tích hợp dù chỉ một phần code của Shop_Camera (như logic tính bảo hành hay API REST) đều bị buộc phải công khai toàn bộ mã nguồn của hệ thống đó — điều này làm giảm mạnh khả năng tái sử dụng trong thực tế.
3. **Gọn nhẹ hơn Apache 2.0:** Với một ứng dụng web thương mại điện tử quy mô vừa xây dựng bằng Flask và PostgreSQL (không chứa thuật toán nghiên cứu sâu cần bảo hộ sáng chế phần mềm riêng), MIT mang lại sự cân bằng tốt nhất giữa tính minh bạch pháp lý và sự đơn giản khi tích hợp.
4. **Tương thích với toàn bộ hệ sinh thái thư viện sử dụng:** Các thư viện lõi của dự án (`Flask`, `Flask-WTF`, `Werkzeug`, `Pillow`, `pytest`) đều dùng giấy phép BSD/MIT/HPND tương thích hoàn toàn với MIT (`psycopg` sử dụng LGPL-3.0, vẫn cho phép phân phối ứng dụng sử dụng thư viện này dưới giấy phép MIT).

---

## 4. Kết luận

**MIT License** phản ánh đúng tinh thần mở, thực dụng và dễ tiếp cận nhất cho **Shop_Camera**.

---

## 5. Kiểm kê Giấy phép Thư viện Phụ thuộc (Dependency License Audit)

Kết quả kiểm tra các gói Python thực tế trong môi trường dự án:

| Thư viện | Giấy phép | Mức độ tương thích với MIT |
|---|---|---|
| `Flask`, `MarkupSafe`, `Werkzeug`, `Jinja2`, `Flask-WTF`, `WTForms`, `click`, `python-dotenv` | BSD-3-Clause | Tương thích hoàn toàn |
| `gunicorn`, `pytest`, `pytest-cov`, `ruff`, `build`, `pluggy`, `iniconfig` | MIT | Tương thích hoàn toàn |
| `pillow` | MIT-CMU | Tương thích hoàn toàn |
| `coverage`, `tzdata`, `packaging` | Apache-2.0 / BSD-2-Clause | Tương thích (Permissive) |
| `psycopg`, `psycopg-pool`, `psycopg-binary` | LGPL-3.0-only | Tương thích ở mức thư viện (sử dụng qua API công khai, không sửa đổi mã nguồn `psycopg`) |
