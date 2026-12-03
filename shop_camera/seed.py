"""Khởi tạo dữ liệu mẫu chuẩn cho hệ thống Shop_Camera trên PostgreSQL."""

import json
from datetime import date, timedelta

from flask import current_app
from werkzeug.security import generate_password_hash

from shop_camera.db import get_conn


def seed_database() -> str:
    """Nạp admin mặc định, hãng, danh mục, máy ảnh/ống kính, serial máy cũ và đơn hàng mẫu."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            # 1. Đảm bảo tài khoản quản trị viên tồn tại
            admin_user = current_app.config["ADMIN_USERNAME"]
            admin_pass = current_app.config["ADMIN_PASSWORD"]
            cur.execute("SELECT id FROM users WHERE username = %s", (admin_user,))
            if cur.fetchone() is None:
                cur.execute(
                    """
                    INSERT INTO users (username, email, password_hash, full_name, role)
                    VALUES (%s, %s, %s, %s, 'admin')
                    """,
                    (
                        admin_user,
                        "admin@shopcamera.vn",
                        generate_password_hash(admin_pass),
                        "Quản trị viên Cửa hàng",
                    ),
                )

            # Kiểm tra nếu đã có sản phẩm thì không seed trùng lặp
            cur.execute("SELECT COUNT(*) AS cnt FROM products")
            if cur.fetchone()["cnt"] > 0:
                return "Cơ sở dữ liệu đã có dữ liệu mẫu, bỏ qua bước nạp lại."

            # 2. Hãng sản xuất
            brands_data = [
                ("Sony", "sony", "Nhật Bản", "Hệ sinh thái Mirrorless ngàm E hàng đầu"),
                ("Canon", "canon", "Nhật Bản", "Thân máy EOS R và ống kính RF chất lượng cao"),
                ("Fujifilm", "fujifilm", "Nhật Bản", "Thiết kế cổ điển, giả lập màu phim đặc trưng"),
                ("Nikon", "nikon", "Nhật Bản", "Hệ ngàm Z sắc nét, bền bỉ"),
                ("Sigma", "sigma", "Nhật Bản", "Ống kính Art/Contemporary đa ngàm khẩu độ lớn"),
                ("Peak Design", "peak-design", "Mỹ", "Phụ kiện dây đeo, túi máy ảnh chuyên nghiệp"),
            ]
            brand_ids: dict[str, int] = {}
            for name, slug, country, desc in brands_data:
                cur.execute(
                    """
                    INSERT INTO brands (name, slug, country, description)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
                    RETURNING id
                    """,
                    (name, slug, country, desc),
                )
                brand_ids[slug] = cur.fetchone()["id"]

            # 3. Danh mục
            categories_data = [
                ("Body Máy Ảnh", "body", "Thân máy Mirrorless, DSLR mới và đã qua sử dụng"),
                ("Ống Kính (Lens)", "lens", "Ống kính góc rộng, chân dung, tele chính hãng & for"),
                ("Combo Kit", "combo", "Bộ thân máy kèm ống kính tiết kiệm chi phí"),
                ("Phụ Kiện", "accessory", "Thẻ nhớ tốc độ cao, pin, sạc, túi máy ảnh, tripod"),
            ]
            cat_ids: dict[str, int] = {}
            for name, slug, desc in categories_data:
                cur.execute(
                    """
                    INSERT INTO categories (name, slug, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
                    RETURNING id
                    """,
                    (name, slug, desc),
                )
                cat_ids[slug] = cur.fetchone()["id"]

            # 4. Sản phẩm (Máy mới, Máy cũ kèm Shutter Count, Ống kính cùng ngàm để test tương thích)
            products_data = [
                {
                    "sku": "SN-A7M4-NEW",
                    "name": "Sony Alpha A7 IV Body (Mới 100%)",
                    "slug": "sony-alpha-a7-iv-body-new",
                    "brand": "sony",
                    "cat": "body",
                    "type": "body",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Sony E",
                    "price": 52_900_000,
                    "orig": 56_900_000,
                    "stock": 5,
                    "warranty": 24,
                    "specs": {
                        "sensor": "Full-Frame Exmor R 33MP",
                        "iso": "100 - 51200",
                        "video": "4K 60fps 10-bit 4:2:2",
                        "ibis": "Chống rung 5 trục (5.5 stops)",
                        "af_points": "759 điểm lấy nét pha",
                        "weight_g": 658,
                    },
                    "desc": "Thân máy Full-Frame đa dụng chuẩn mực cho cả chụp ảnh thương mại lẫn quay phim 4K 10-bit.",
                    "units": [
                        ("SN-A7M4-000101", 0, "Mới nguyên seal chính hãng Sony VN"),
                        ("SN-A7M4-000102", 0, "Mới nguyên seal chính hãng Sony VN"),
                    ],
                },
                {
                    "sku": "SN-A7M3-USED-01",
                    "name": "Sony Alpha A7 III Body (Cũ 98% · 12k Shot)",
                    "slug": "sony-alpha-a7-iii-body-used-12k",
                    "brand": "sony",
                    "cat": "body",
                    "type": "body",
                    "cond": "used",
                    "pct": 98,
                    "mount": "Sony E",
                    "price": 26_500_000,
                    "orig": 34_900_000,
                    "stock": 1,
                    "warranty": 6,
                    "specs": {
                        "sensor": "Full-Frame BSI CMOS 24.2MP",
                        "iso": "100 - 51200",
                        "video": "4K 30fps Full Pixel Readout",
                        "ibis": "Chống rung 5 trục (5.0 stops)",
                        "af_points": "693 điểm lấy nét pha",
                        "weight_g": 650,
                    },
                    "desc": "Máy đã qua sử dụng, cảm biến sạch không điểm chết, đầy đủ hộp, pin zin FZ100 và dây đeo.",
                    "units": [
                        ("SN-A7M3-88421", 12450, "Ngoại hình 98%, cao su chắc chắn, màn hình đã dán cường lực"),
                    ],
                },
                {
                    "sku": "SN-FE2470GM2-NEW",
                    "name": "Sony FE 24-70mm f/2.8 GM II (Ngàm Sony E)",
                    "slug": "sony-fe-24-70mm-f28-gm-ii",
                    "brand": "sony",
                    "cat": "lens",
                    "type": "lens",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Sony E",
                    "price": 47_500_000,
                    "orig": 49_990_000,
                    "stock": 4,
                    "warranty": 12,
                    "specs": {
                        "focal_length": "24-70mm",
                        "aperture": "f/2.8 - f/22",
                        "filter_mm": 82,
                        "motor": "4 motor XD Linear siêu êm",
                        "weight_g": 695,
                    },
                    "desc": "Ống kính zoom tiêu chuẩn dòng G Master thế hệ 2, nhẹ hơn 20% và độ nét tâm rìa xuất sắc.",
                    "units": [],
                },
                {
                    "sku": "SG-35F14-E-USED",
                    "name": "Sigma 35mm f/1.4 DG DN Art for Sony E (Cũ 99%)",
                    "slug": "sigma-35mm-f14-dg-dn-art-sony-e-used",
                    "brand": "sigma",
                    "cat": "lens",
                    "type": "lens",
                    "cond": "used",
                    "pct": 99,
                    "mount": "Sony E",
                    "price": 13_800_000,
                    "orig": 18_900_000,
                    "stock": 1,
                    "warranty": 6,
                    "specs": {
                        "focal_length": "35mm",
                        "aperture": "f/1.4 - f/16",
                        "filter_mm": 67,
                        "motor": "Stepping Motor",
                        "weight_g": 645,
                    },
                    "desc": "Kính trong vắt không mốc rễ tre, vòng khẩu mượt, kèm hood và túi đựng zin Sigma.",
                    "units": [
                        ("SG-35ART-559012", None, "Đẹp như mới 99%, đủ box, tặng filter UV B+W"),
                    ],
                },
                {
                    "sku": "FJ-XT5-NEW",
                    "name": "Fujifilm X-T5 Body Silver (Mới 100%)",
                    "slug": "fujifilm-x-t5-body-silver-new",
                    "brand": "fujifilm",
                    "cat": "body",
                    "type": "body",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Fujifilm X",
                    "price": 41_900_000,
                    "orig": 43_990_000,
                    "stock": 3,
                    "warranty": 24,
                    "specs": {
                        "sensor": "APS-C X-Trans CMOS 5 HR 40.2MP",
                        "iso": "125 - 12800",
                        "video": "6.2K 30fps / 4K 60fps",
                        "ibis": "Chống rung 5 trục (7.0 stops)",
                        "weight_g": 557,
                    },
                    "desc": "Thiết kế vòng xoay cơ khí cổ điển với 19 chế độ giả lập màu phim trứ danh của Fujifilm.",
                    "units": [],
                },
                {
                    "sku": "FJ-XF35F14-USED",
                    "name": "Fujinon XF 35mm f/1.4 R (Cũ 96%)",
                    "slug": "fujinon-xf-35mm-f14-r-used",
                    "brand": "fujifilm",
                    "cat": "lens",
                    "type": "lens",
                    "cond": "used",
                    "pct": 96,
                    "mount": "Fujifilm X",
                    "price": 8_400_000,
                    "orig": 13_490_000,
                    "stock": 1,
                    "warranty": 6,
                    "specs": {
                        "focal_length": "35mm (53mm FF eqv)",
                        "aperture": "f/1.4 - f/16",
                        "filter_mm": 52,
                        "weight_g": 187,
                    },
                    "desc": "Ống kính huyền thoại ngàm X với chất bokeh mịn màng, nhỏ gọn mang đi hằng ngày.",
                    "units": [
                        ("FJ-35R-210394", None, "Ngoại hình 96%, hood kim loại trầy nhẹ viền, kính đẹp"),
                    ],
                },
                {
                    "sku": "CN-R6M2-NEW",
                    "name": "Canon EOS R6 Mark II Body (Chính Hãng)",
                    "slug": "canon-eos-r6-mark-ii-body",
                    "brand": "canon",
                    "cat": "body",
                    "type": "body",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Canon RF",
                    "price": 53_500_000,
                    "orig": 58_000_000,
                    "stock": 2,
                    "warranty": 24,
                    "specs": {
                        "sensor": "Full-Frame CMOS 24.2MP",
                        "iso": "100 - 102400",
                        "video": "4K 60fps Oversampled 6K",
                        "ibis": "Lên tới 8.0 stops kết hợp lens IS",
                        "weight_g": 670,
                    },
                    "desc": "Tốc độ chụp liên tiếp 40 fps màn trập điện tử và bắt nét AI nhận diện mắt người/xe cộ.",
                    "units": [],
                },
                {
                    "sku": "CN-RF50F18-NEW",
                    "name": "Canon RF 50mm f/1.8 STM (Ngàm Canon RF)",
                    "slug": "canon-rf-50mm-f18-stm",
                    "brand": "canon",
                    "cat": "lens",
                    "type": "lens",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Canon RF",
                    "price": 4_950_000,
                    "orig": 5_500_000,
                    "stock": 8,
                    "warranty": 12,
                    "specs": {
                        "focal_length": "50mm",
                        "aperture": "f/1.8 - f/22",
                        "filter_mm": 43,
                        "motor": "STM Stepping Motor",
                        "weight_g": 160,
                    },
                    "desc": "Ống kính chân dung xóa phông quốc dân nhỏ gọn nhất cho hệ Canon EOS R.",
                    "units": [],
                },
                {
                    "sku": "NK-Z6II-KIT",
                    "name": "Combo Nikon Z6 II + Z 24-70mm f/4 S",
                    "slug": "combo-nikon-z6-ii-24-70-f4-s",
                    "brand": "nikon",
                    "cat": "combo",
                    "type": "combo",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Nikon Z",
                    "price": 46_800_000,
                    "orig": 52_000_000,
                    "stock": 2,
                    "warranty": 24,
                    "specs": {
                        "sensor": "Full-Frame BSI 24.5MP",
                        "lens_included": "Nikkor Z 24-70mm f/4 S",
                        "video": "4K 60fps UHD",
                        "dual_slots": "CFexpress Type B + SD UHS-II",
                        "weight_g": 1205,
                    },
                    "desc": "Bộ combo tối ưu cho chụp sự kiện, du lịch với hai khe thẻ nhớ an toàn.",
                    "units": [],
                },
                {
                    "sku": "PD-SLIDE-LITE-BLK",
                    "name": "Dây đeo máy ảnh Peak Design Slide Lite V3 (Đen)",
                    "slug": "peak-design-slide-lite-v3-black",
                    "brand": "peak-design",
                    "cat": "accessory",
                    "type": "accessory",
                    "cond": "new",
                    "pct": 100,
                    "mount": "Universal",
                    "price": 1_550_000,
                    "orig": 1_750_000,
                    "stock": 15,
                    "warranty": 12,
                    "specs": {
                        "max_load_kg": 90,
                        "width_mm": 32,
                        "anchor_links": "4 chốt Anchor thế hệ V4",
                    },
                    "desc": "Dây đeo tháo lắp nhanh tương thích mọi dòng máy ảnh Mirrorless và DSLR.",
                    "units": [],
                },
            ]

            prod_ids: dict[str, int] = {}
            for p in products_data:
                cur.execute(
                    """
                    INSERT INTO products (
                        sku, name, slug, brand_id, category_id, product_type,
                        condition, condition_percent, mount_type, price, original_price,
                        stock, warranty_months, specs, description
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                    RETURNING id
                    """,
                    (
                        p["sku"],
                        p["name"],
                        p["slug"],
                        brand_ids[p["brand"]],
                        cat_ids[p["cat"]],
                        p["type"],
                        p["cond"],
                        p["pct"],
                        p["mount"],
                        p["price"],
                        p["orig"],
                        p["stock"],
                        p["warranty"],
                        json.dumps(p["specs"], ensure_ascii=False),
                        p["desc"],
                    ),
                )
                pid = cur.fetchone()["id"]
                prod_ids[p["sku"]] = pid

                for sn, shot, note in p["units"]:
                    cur.execute(
                        """
                        INSERT INTO product_units (product_id, serial_number, shutter_count, cosmetic_note, status)
                        VALUES (%s, %s, %s, %s, 'available')
                        """,
                        (pid, sn, shot, note),
                    )

            # 5. Một đơn hàng mẫu đã hoàn tất + phiếu bảo hành để test trang Tra cứu bảo hành & Dashboard
            today = date.today()
            cur.execute(
                """
                INSERT INTO orders (
                    order_code, customer_name, phone, email, delivery_method,
                    shipping_address, payment_method, subtotal, shipping_fee,
                    deposit_amount, total_amount, note, status
                ) VALUES (
                    'CAM-SAMPLE-001', 'Nguyễn Minh Khôi', '0912345678', 'khoi.nguyen@example.com',
                    'pickup', 'Nhận & kiểm tra máy trực tiếp tại Shop (77 Nguyễn Huệ, Huế)',
                    'deposit_store', 52900000, 0, 5290000, 52900000,
                    'Khách đã test cảm biến tại quầy', 'Hoàn tất'
                ) RETURNING id
                """
            )
            sample_order_id = cur.fetchone()["id"]

            cur.execute(
                """
                INSERT INTO order_items (
                    order_id, product_id, product_name_snapshot, serial_snapshot,
                    unit_price, quantity, warranty_months
                ) VALUES (
                    %s, %s, %s, 'SN-A7M4-DEMO99',
                    52900000, 1, 24
                ) RETURNING id
                """,
                (sample_order_id, prod_ids["SN-A7M4-NEW"], "Sony Alpha A7 IV Body (Mới 100%)"),
            )
            sample_item_id = cur.fetchone()["id"]

            cur.execute(
                """
                INSERT INTO order_status_history (order_id, status, note, changed_by)
                VALUES
                    (%s, 'Chờ xác nhận', 'Khách đặt giữ máy online', 'customer'),
                    (%s, 'Hoàn tất', 'Khách đã thanh toán đủ và nhận máy tại cửa hàng', 'admin')
                """,
                (sample_order_id, sample_order_id),
            )

            cur.execute(
                """
                INSERT INTO warranties (
                    warranty_code, order_id, order_item_id, product_id, serial_number,
                    customer_name, customer_phone, start_date, end_date, status, note
                ) VALUES (
                    'BH-2026-0001', %s, %s, %s, 'SN-A7M4-DEMO99',
                    'Nguyễn Minh Khôi', '0912345678', %s, %s, 'active',
                    'Bảo hành chính hãng thân máy 24 tháng'
                )
                """,
                (
                    sample_order_id,
                    sample_item_id,
                    prod_ids["SN-A7M4-NEW"],
                    today,
                    today + timedelta(days=24 * 30),
                ),
            )

            # 6. Một đơn hàng đang chờ xác nhận cho Dashboard Admin
            cur.execute(
                """
                INSERT INTO orders (
                    order_code, customer_name, phone, email, delivery_method,
                    shipping_address, payment_method, subtotal, shipping_fee,
                    deposit_amount, total_amount, note, status
                ) VALUES (
                    'CAM-SAMPLE-002', 'Trần Thảo Vy', '0987654321', 'vy.tran@example.com',
                    'ship', '25 Lê Lợi, TP Huế', 'cod',
                    1550000, 35000, 0, 1585000,
                    'Giao giờ hành chính', 'Chờ xác nhận'
                ) RETURNING id
                """
            )
            pending_order_id = cur.fetchone()["id"]
            cur.execute(
                """
                INSERT INTO order_items (
                    order_id, product_id, product_name_snapshot, serial_snapshot,
                    unit_price, quantity, warranty_months
                ) VALUES (
                    %s, %s, 'Dây đeo máy ảnh Peak Design Slide Lite V3 (Đen)', '',
                    1550000, 1, 12
                )
                """,
                (pending_order_id, prod_ids["PD-SLIDE-LITE-BLK"]),
            )
            cur.execute(
                """
                INSERT INTO order_status_history (order_id, status, note, changed_by)
                VALUES (%s, 'Chờ xác nhận', 'Khách hàng đặt đơn trên website', 'customer')
                """,
                (pending_order_id,),
            )

            conn.commit()
            return "Đã khởi tạo dữ liệu mẫu Shop_Camera thành công."
