"""Khởi tạo dữ liệu mẫu chuẩn cho hệ thống Shop_Camera trên PostgreSQL."""

import gzip
import json
from datetime import date, timedelta
from pathlib import Path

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

            # Kiểm tra nếu đã có sản phẩm gốc thì chỉ chạy bổ sung nâng cấp idempotent
            cur.execute("SELECT COUNT(*) AS cnt FROM products")
            if cur.fetchone()["cnt"] > 0:
                _seed_camera_enhancements(cur)
                conn.commit()
                return "Đã đồng bộ dữ liệu nâng cấp ngành máy ảnh."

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

            _seed_camera_enhancements(cur)
            conn.commit()
            return "Đã khởi tạo dữ liệu mẫu Shop_Camera thành công."


def _seed_camera_enhancements(cur) -> None:
    """Nạp bổ sung dữ liệu chuyên ngành (biến thể Kit/Ngàm, giá Liên hệ, Quà tặng, Đánh giá, RMA) idempotent."""
    extra_brands = [
        ("Laowa", "laowa", "Trung Quốc", "Ống kính góc siêu rộng & Tilt-Shift đa ngàm độc đáo"),
        ("DJI", "dji", "Trung Quốc", "Flycam, Action Camera và Gimbal chống rung chuẩn điện ảnh"),
        ("Ricoh", "ricoh", "Nhật Bản", "Máy ảnh Compact APS-C đường phố GR Series huyền thoại"),
        ("3M Wrap", "3m-wrap", "Mỹ", "Skin dán bảo vệ thân máy và ống kính chất liệu 3M"),
    ]
    brand_ids: dict[str, int] = {}
    for name, slug, country, desc in extra_brands:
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

    for existing_slug in ("sony", "canon", "fujifilm", "nikon", "sigma", "peak-design"):
        cur.execute("SELECT id FROM brands WHERE slug = %s", (existing_slug,))
        row = cur.fetchone()
        if row:
            brand_ids[existing_slug] = row["id"]

    extra_cats = [
        ("Flycam & Gimbal", "flycam-gimbal", "Thiết bị bay không người lái & tay cầm chống rung"),
        ("Skin 3M Bảo vệ", "skin-3m", "Skin cắt CNC chính xác chống trầy xước cho máy ảnh & lens"),
    ]
    cat_ids: dict[str, int] = {}
    for name, slug, desc in extra_cats:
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

    for existing_slug in ("body", "lens", "combo", "accessory"):
        cur.execute("SELECT id FROM categories WHERE slug = %s", (existing_slug,))
        row = cur.fetchone()
        if row:
            cat_ids[existing_slug] = row["id"]

    # Gắn gói quà tặng mặc định và luật bao test cho các sản phẩm chính nếu chưa có
    default_gifts = json.dumps(
        [
            {"title": "Tặng hộp chống ẩm + Ẩm kế điện tử", "value": 250000},
            {"title": "Dán cường lực màn hình JJC chống xước", "value": 150000},
            {"title": "Vệ sinh cảm biến & cân nét miễn phí trọn đời", "value": 0},
        ],
        ensure_ascii=False,
    )
    cur.execute(
        """
        UPDATE products
        SET gifts_json = %s::jsonb
        WHERE product_type IN ('body', 'combo') AND gifts_json = '[]'::jsonb
        """,
        (default_gifts,),
    )
    cur.execute(
        """
        UPDATE products
        SET origin_type = 'used', test_days = 30
        WHERE condition = 'used' AND origin_type <> 'used'
        """
    )

    showcase_products = [
        {
            "sku": "CN-R50V-NEW",
            "name": "Canon EOS R50 V (Vlog 4K · Quay Dọc Chuyên Nghiệp)",
            "slug": "canon-eos-r50-v-vlog-4k",
            "brand": "canon",
            "cat": "body",
            "type": "body",
            "cond": "new",
            "pct": 100,
            "origin": "official_new",
            "test_days": 15,
            "mount": "Canon RF",
            "price": 17_490_000,
            "orig": 19_900_000,
            "stock": 7,
            "warranty": 24,
            "contact": False,
            "highlights": ["Quay 4K 60p không crop", "Chế độ quay dọc Vertical Video & Live Button", "Chính hãng Canon VN · Bao test 15 ngày"],
            "gifts": [
                {"title": "Thẻ nhớ SD 64GB UHS-I V30 quay 4K", "value": 320000},
                {"title": "Bộ vệ sinh sensor miễn phí trọn đời", "value": 0},
            ],
            "specs": {"sensor": "APS-C CMOS 24.2MP", "video": "4K 60p Oversampled", "mount": "Canon RF-S", "weight_g": 370},
            "desc": "Thân máy mirrorless tối ưu cho nhà sáng tạo nội dung với nhiều tùy chọn Body Only hoặc Kit 14-30mm PZ.",
            "variants": [
                ("CN-R50V-BODY", "Body Only (Thân máy)", "Canon RF", 17_490_000, 19_900_000, 4, True),
                ("CN-R50V-KIT1430", "Kèm Kit RF-S 14-30mm f/4-6.3 IS STM PZ", "Canon RF", 22_990_000, 25_500_000, 3, False),
            ],
        },
        {
            "sku": "LW-55TS-MULTI",
            "name": "Laowa 55mm f/2.8 Tilt-Shift 1X Macro (Đa Ngàm)",
            "slug": "laowa-55mm-f28-tilt-shift-macro",
            "brand": "laowa",
            "cat": "lens",
            "type": "lens",
            "cond": "new",
            "pct": 100,
            "origin": "official_new",
            "test_days": 15,
            "mount": "Sony E",
            "price": 30_800_000,
            "orig": 33_500_000,
            "stock": 6,
            "warranty": 24,
            "contact": False,
            "highlights": ["Tilt +-10° & Shift +-12mm chuyên chụp kiến trúc/sản phẩm", "Độ phóng đại Macro 1:1", "Hỗ trợ Sony E, Canon RF, Nikon Z"],
            "gifts": [{"title": "Filter UV Nano Bảo vệ kính trước", "value": 650000}],
            "specs": {"focal_length": "55mm", "aperture": "f/2.8 - f/22", "macro": "1X", "weight_g": 1345},
            "desc": "Ống kính kiến trúc và sản phẩm chuyên dụng từ Laowa với 3 tùy chọn ngàm chính hãng.",
            "variants": [
                ("LW-55TS-E", "Ngàm Sony E", "Sony E", 30_800_000, 33_500_000, 3, True),
                ("LW-55TS-RF", "Ngàm Canon RF", "Canon RF", 31_200_000, 33_500_000, 2, False),
                ("LW-55TS-Z", "Ngàm Nikon Z", "Nikon Z", 31_200_000, 33_500_000, 1, False),
            ],
        },
        {
            "sku": "DJI-MINI5P-FMC",
            "name": "DJI Mini 5 Pro Fly More Combo Plus (RC 2)",
            "slug": "dji-mini-5-pro-fly-more-combo-plus",
            "brand": "dji",
            "cat": "flycam-gimbal",
            "type": "drone",
            "cond": "new",
            "pct": 100,
            "origin": "official_new",
            "test_days": 15,
            "mount": "Universal",
            "price": 24_990_000,
            "orig": 26_900_000,
            "stock": 4,
            "warranty": 12,
            "contact": False,
            "highlights": ["Cảm biến 1-inch thế hệ mới", "Tránh vật cản đa hướng 360°", "Kèm tay cầm màn hình DJI RC 2 & 3 pin Plus"],
            "gifts": [{"title": "Thẻ nhớ microSD 128GB Extreme Pro", "value": 450000}],
            "specs": {"sensor": "1-inch CMOS 50MP", "flight_time": "45 phút/pin", "transmission": "O4 20km", "weight_g": 249},
            "desc": "Bộ Flycam nhỏ gọn dưới 249g đầy đủ 3 pin thông minh, hub sạc hai chiều và túi đeo DJI.",
            "variants": [
                ("DJI-MINI5P-STD", "Bản Đơn (RC-N3)", "Universal", 19_490_000, 20_900_000, 2, False),
                ("DJI-MINI5P-FMP", "Fly More Combo Plus (RC 2 · 3 Pin)", "Universal", 24_990_000, 26_900_000, 2, True),
            ],
        },
        {
            "sku": "SKIN-X100VI-3M",
            "name": "Skin 3M Bảo Vệ Cho Fujifilm X100VI (Cắt CNC Chuẩn)",
            "slug": "skin-3m-fujifilm-x100vi",
            "brand": "3m-wrap",
            "cat": "skin-3m",
            "type": "skin",
            "cond": "new",
            "pct": 100,
            "origin": "official_new",
            "test_days": 15,
            "mount": "Universal",
            "price": 390_000,
            "orig": 450_000,
            "stock": 18,
            "warranty": 0,
            "contact": False,
            "highlights": ["Keo 3M 2080 chính hãng không để lại keo khi bóc", "Tặng công dán miễn phí tại shop"],
            "gifts": [{"title": "Miễn phí công dán hoàn thiện tại cửa hàng", "value": 0}],
            "specs": {"material": "Vinyl 3M Cast 2080", "compatibility": "Fujifilm X100VI"},
            "desc": "Bộ skin bảo vệ toàn bộ thân máy Fujifilm X100VI khỏi trầy xước và mồ hôi tay.",
            "variants": [
                ("SKIN-X100VI-BLK", "Họa tiết Black Matrix", "Universal", 390_000, 450_000, 8, True),
                ("SKIN-X100VI-CAMO", "Họa tiết Shadow Camo", "Universal", 420_000, 480_000, 6, False),
                ("SKIN-X100VI-NORD", "Họa tiết Nordic Titanium", "Universal", 420_000, 480_000, 4, False),
            ],
        },
        {
            "sku": "RC-GR4-MONO",
            "name": "Ricoh GR IV Monochrome Edition (Đặt Trước)",
            "slug": "ricoh-gr-iv-monochrome",
            "brand": "ricoh",
            "cat": "body",
            "type": "body",
            "cond": "new",
            "pct": 100,
            "origin": "imported_new",
            "test_days": 30,
            "mount": "Universal",
            "price": 0,
            "orig": None,
            "stock": 0,
            "warranty": 12,
            "contact": True,
            "highlights": ["Cảm biến đơn sắc chuyên ảnh Đen Trắng", "Phiên bản giới hạn — Liên hệ giữ suất"],
            "gifts": [],
            "specs": {"sensor": "APS-C Monochrome 26MP", "lens": "28mm f/2.8 GR", "weight_g": 262},
            "desc": "Phiên bản giới hạn đặt hàng theo lô nhập khẩu. Vui lòng liên hệ hotline cửa hàng để nhận báo giá theo ngày.",
            "variants": [
                ("RC-GR4-MONO-STD", "Phiên bản Đặt Trước (Liên hệ)", "Universal", 0, None, 0, True),
            ],
        },
    ]

    for item in showcase_products:
        cur.execute("SELECT id FROM products WHERE sku = %s", (item["sku"],))
        row = cur.fetchone()
        if row:
            pid = row["id"]
        else:
            cur.execute(
                """
                INSERT INTO products (
                    sku, name, slug, brand_id, category_id, product_type,
                    condition, condition_percent, origin_type, test_days, mount_type,
                    price, original_price, stock, warranty_months, is_contact_only,
                    highlights_json, gifts_json, specs, description
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s)
                RETURNING id
                """,
                (
                    item["sku"],
                    item["name"],
                    item["slug"],
                    brand_ids[item["brand"]],
                    cat_ids[item["cat"]],
                    item["type"],
                    item["cond"],
                    item["pct"],
                    item["origin"],
                    item["test_days"],
                    item["mount"],
                    item["price"],
                    item["orig"],
                    item["stock"],
                    item["warranty"],
                    item["contact"],
                    json.dumps(item["highlights"], ensure_ascii=False),
                    json.dumps(item["gifts"], ensure_ascii=False),
                    json.dumps(item["specs"], ensure_ascii=False),
                    item["desc"],
                ),
            )
            pid = cur.fetchone()["id"]

        for v_sku, v_label, v_mount, v_price, v_orig, v_stock, v_def in item["variants"]:
            cur.execute(
                """
                INSERT INTO product_variants (
                    product_id, sku, variant_label, mount_code, price, original_price, stock, is_default
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (sku) DO NOTHING
                """,
                (pid, v_sku, v_label, v_mount, v_price, v_orig, v_stock, v_def),
            )

    # Tự tạo 1 variant mặc định cho những sản phẩm cũ chưa có trong product_variants
    cur.execute(
        """
        INSERT INTO product_variants (product_id, sku, variant_label, mount_code, price, original_price, stock, is_default)
        SELECT p.id, p.sku || '-STD',
               CASE WHEN p.mount_type <> '' THEN 'Tiêu chuẩn (' || p.mount_type || ')' ELSE 'Tiêu chuẩn' END,
               p.mount_type, p.price, p.original_price, p.stock, TRUE
        FROM products p
        WHERE NOT EXISTS (SELECT 1 FROM product_variants pv WHERE pv.product_id = p.id)
        ON CONFLICT (sku) DO NOTHING
        """
    )

    # Đánh giá mẫu để trang chi tiết có dữ liệu thực
    cur.execute("SELECT COUNT(*) AS cnt FROM product_reviews")
    if cur.fetchone()["cnt"] == 0:
        cur.execute("SELECT id FROM products WHERE sku = 'SN-A7M4-NEW'")
        a7m4 = cur.fetchone()
        if a7m4:
            cur.execute(
                """
                INSERT INTO product_reviews (product_id, reviewer_name, rating, comment)
                VALUES
                    (%s, 'Hoàng Gia Huy', 5, 'Máy chính hãng nguyên seal, kiểm tra số shot bằng 0 tại quầy và hỗ trợ test nét với lens Sigma rất nhiệt tình.'),
                    (%s, 'Trần Đức Minh', 5, 'Nhận được hộp chống ẩm và dán cường lực kèm gói vệ sinh sensor miễn phí, rất đáng tin.')
                """,
                (a7m4["id"], a7m4["id"]),
            )

    # Phiếu bảo hành / sửa chữa RMA mẫu cho UC06 & UC10
    cur.execute(
        """
        INSERT INTO warranty_service_tickets (
            ticket_code, serial_number, customer_name, customer_phone,
            device_name, service_type, shutter_count, received_accessories,
            issue_description, estimated_cost, status, admin_note
        ) VALUES (
            'RMA-2026001', 'SN-A7M4-DEMO99', 'Nguyễn Minh Khôi', '0912345678',
            'Sony Alpha A7 IV Body', 'cleaning_calibration', 14200,
            'Thân máy + Pin FZ100 zin + Nắp body',
            'Khách yêu cầu vệ sinh cảm biến định kỳ và kiểm tra chống rung IBIS.',
            0, 'repairing', 'Kỹ thuật viên đang thổi bụi cảm biến & test trục IBIS miễn phí'
        )
        ON CONFLICT (ticket_code) DO NOTHING
        """
    )

    _enrich_catalog_media_and_specs(cur)


def _enrich_catalog_media_and_specs(cur) -> None:
    """Bổ sung ảnh thực tế cục bộ, thông số kỹ thuật 8–11 dòng chuẩn hãng và mô tả chi tiết cho toàn bộ 15 SKU."""
    enrichment: dict[str, dict] = {
        "SN-A7M4-NEW": {
            "image": "img/products/sony-a7m4.jpg",
            "highlights": [
                "Cảm biến Full-Frame BSI CMOS 33.0MP + BIONZ XR thế hệ mới",
                "Quay 4K 60p 10-bit 4:2:2 S-Log3 / S-Cinetone chuyên nghiệp",
                "Lấy nét Real-time Eye AF 759 điểm pha cho Người, Động vật & Chim",
                "Chống rung 5 trục trong thân máy IBIS 5.5 stops",
            ],
            "specs": {
                "Cảm biến": "33.0MP Full-Frame Exmor R BSI CMOS",
                "Bộ xử lý": "BIONZ XR",
                "Ngàm ống kính": "Sony E-mount",
                "Chống rung IBIS": "5 trục · Hiệu quả 5.5 stops",
                "Hệ thống lấy nét": "759 điểm lấy nét pha · Real-time Eye AF",
                "Quay video": "4K 30p (oversample 7K) · 4K 60p (Super 35) 10-bit 4:2:2",
                "Kính ngắm & Màn hình": "EVF OLED 3.69M điểm · LCD xoay lật 3.0 inch cảm ứng",
                "Thẻ nhớ & Pin": "1x CFexpress Type A/SD + 1x SD UHS-II · Pin NP-FZ100 (~580 shot)",
                "Trọng lượng": "658g (gồm pin và thẻ nhớ)",
                "Trong hộp gồm có": "Thân máy Sony A7 IV, Pin NP-FZ100, Cáp USB-C, Dây đeo, Nắp body",
            },
            "desc": "Sony Alpha A7 IV là mẫu máy ảnh Hybrid tiêu chuẩn cho cả nhiếp ảnh thương mại lẫn quay phim 4K 10-bit. Bảo hành chính hãng Sony Việt Nam 24 tháng, hỗ trợ kiểm tra số shot bằng 0 và cân nét miễn phí tại Showroom.",
        },
        "SN-A7M3-USED-01": {
            "image": "img/products/sony-a7m3.jpg",
            "highlights": [
                "Kiểm định ngoại hình đẹp 98% · Shutter Count xác thực ~12k shot",
                "Cảm biến Full-Frame 24.2MP khử nhiễu ISO thấp sáng vượt trội",
                "Bao test lỗi 1 đổi 1 trong 30 ngày · Bảo hành toàn diện 6 tháng",
            ],
            "specs": {
                "Cảm biến": "24.2MP Full-Frame Exmor R BSI CMOS",
                "Dải ISO": "100 - 51.200 (mở rộng 50 - 204.800)",
                "Lấy nét": "693 điểm pha phủ 93% khung hình · Eye AF",
                "Chống rung IBIS": "5 trục 5.0 stops",
                "Chụp liên tiếp": "10 khung hình/giây (Buffer lớn)",
                "Quay video": "4K 30p (Full-frame đọc toàn pixel) · S-Log3 / HLG",
                "Khe thẻ nhớ": "2 khe SD (1 khe UHS-II)",
                "Pin & Trọng lượng": "NP-FZ100 (~710 shot) · 650g",
                "Tình trạng kiểm định": "Ngoại hình 98%, cảm biến sạch không điểm chết",
            },
            "desc": "Sony Alpha A7 III đã qua kiểm định kỹ thuật 18 bước tại Shop_Camera. Cam kết nguyên zin chưa sửa chữa, đi kèm đầy đủ pin zin, sạc và gói vệ sinh cảm biến miễn phí định kỳ.",
        },
        "SN-FE2470GM2-NEW": {
            "image": "img/products/sony-2470gm2.jpg",
            "highlights": [
                "Ống kính G Master II nhẹ nhất phân khúc 24-70mm f/2.8 (chỉ 695g)",
                "4 mô-tơ XD Linear bắt nét siêu nhanh, êm tuyệt đối khi quay phim",
                "Lớp phủ Nano AR II hạn chế lóe sáng & viền tím tối đa",
            ],
            "specs": {
                "Tiêu cự": "24-70mm (Full-Frame Sony E)",
                "Khẩu độ": "f/2.8 - f/22 (11 lá khẩu tròn)",
                "Cấu trúc quang học": "20 thấu kính / 15 nhóm (2 XA, 3 Aspherical, 2 ED, 2 Super ED)",
                "Động cơ lấy nét": "4x XD Linear Motors",
                "Khoảng cách lấy nét gần nhất": "0.21m (tại 24mm) / 0.30m (tại 70mm)",
                "Đường kính Filter": "82mm",
                "Tính năng thân ống": "Vòng khẩu vật lý (Click/De-click) · Công tắc Zoom Smoothness",
                "Trọng lượng": "695g",
                "Trong hộp gồm có": "Ống kính, Hood ALC-SH168, Túi đựng chính hãng Sony, Nắp trước/sau",
            },
            "desc": "Sony FE 24-70mm f/2.8 GM II thế hệ thứ 2 mang lại độ sắc nét tiệm cận ống kính Fix trên toàn dải tiêu cự zoom, trọng lượng giảm 22% so với đời đầu.",
        },
        "SG-35F14-E-USED": {
            "image": "img/products/sigma-35f14-art.jpg",
            "highlights": [
                "Thấu kính Art thiết kế thuần Mirrorless cho ngàm Sony E (nhẹ 640g)",
                "11 lá khẩu tròn cho bokeh mượt mà, kiểm soát quang sai tối ưu",
                "Kiểm định thấu kính sạch không mốc rễ · Bao test 30 ngày",
            ],
            "specs": {
                "Tiêu cự & Khẩu độ": "35mm f/1.4 - f/16 (Full-Frame)",
                "Ngàm tương thích": "Sony E-mount",
                "Cấu trúc quang học": "15 thấu kính / 11 nhóm (SLD, ELD, FLD, Aspherical)",
                "Số lá khẩu": "11 lá khẩu tròn",
                "Động cơ lấy nét": "Stepping Motor (STM) êm & mượt",
                "Khoảng cách lấy nét gần nhất": "30cm",
                "Đường kính Filter": "67mm",
                "Trọng lượng": "640g · Có gioăng kháng thời tiết",
            },
            "desc": "Sigma 35mm f/1.4 DG DN Art phiên bản Cũ 99% gần như mới, vòng khẩu De-click và khóa Iris Lock đầy đủ, lý tưởng cho chụp đường phố, sự kiện và chân dung môi trường.",
        },
        "FJ-XT5-NEW": {
            "image": "img/products/fujifilm-xt5.jpg",
            "highlights": [
                "Cảm biến 40.2MP X-Trans CMOS 5 HR chi tiết siêu cao · Pixel Shift 160MP",
                "Thiết kế cổ điển 3 vòng xoay cơ học tốc độ/ISO/bù trừ sáng đặc trưng",
                "Quay video 6.2K/30p 10-bit · 19 giả lập màu phim Film Simulation",
            ],
            "specs": {
                "Cảm biến": "40.2MP APS-C X-Trans CMOS 5 HR BSI",
                "Bộ xử lý": "X-Processor 5",
                "Ngàm ống kính": "Fujifilm X-mount",
                "Chống rung IBIS": "5 trục lên đến 7.0 stops",
                "Tốc độ chụp liên tiếp": "15 fps (Cơ) · 20 fps (Điện tử 1.29x crop)",
                "Quay video": "6.2K/30p 4:2:2 10-bit · 4K/60p · F-Log2",
                "Kính ngắm & Màn hình": "EVF OLED 3.69M điểm · LCD lật 3 chiều 3.0 inch",
                "Pin & Thẻ nhớ": "2 khe SD UHS-II · Pin NP-W235 (~740 tấm Eco)",
                "Trọng lượng": "557g (gồm pin và thẻ nhớ)",
                "Trong hộp gồm có": "Thân máy Fujifilm X-T5 Silver, Pin NP-W235, Adapter sạc USB, Dây đeo",
            },
            "desc": "Fujifilm X-T5 Silver kết hợp vẻ đẹp máy phim hoài cổ với sức mạnh cảm biến 40.2MP và chống rung 7 stops, tối ưu cho nhiếp ảnh phong cảnh, đời thường và du lịch.",
        },
        "FJ-XF35F14-USED": {
            "image": "img/products/fujinon-35f14.jpg",
            "highlights": [
                "Ống kính 'Huyền thoại' Fujifilm với chất ảnh 3D Pop & màu sắc giàu cảm xúc",
                "Siêu nhỏ gọn chỉ 187g — Cân bằng hoàn hảo trên thân X-T5 / X-E4 / X-Pro",
            ],
            "specs": {
                "Tiêu cự quy đổi": "35mm (tương đương ~53mm trên Full-Frame)",
                "Khẩu độ": "f/1.4 - f/16 (7 lá khẩu)",
                "Cấu trúc quang học": "8 thấu kính / 6 nhóm (1 thấu kính phi cầu đúc thủy tinh)",
                "Đường kính Filter": "52mm",
                "Khoảng cách lấy nét gần nhất": "28cm",
                "Trọng lượng": "187g · Hood kim loại vuông zin",
            },
            "desc": "Fujinon XF 35mm f/1.4 R bản cũ tuyển chọn 96%, thấu kính trước sau trong vắt không trầy xước, tặng kèm hood kim loại và nắp đậy cao su zin.",
        },
        "CN-R6M2-NEW": {
            "image": "img/products/canon-r6m2.jpg",
            "highlights": [
                "Tốc độ chụp điện tử 40 fps không blackout · RAW Burst pre-shooting",
                "Quay 4K 60p không crop (oversampled từ 6K) + Canon Log 3 10-bit",
                "Dual Pixel CMOS AF II nhận diện thông minh Ngựa, Tàu hỏa, Máy bay & Người",
            ],
            "specs": {
                "Cảm biến": "24.2MP Full-Frame CMOS thế hệ mới",
                "Bộ xử lý": "DIGIC X",
                "Ngàm ống kính": "Canon RF-mount",
                "Chống rung IBIS": "5 trục lên đến 8.0 stops (kết hợp IS ống kính)",
                "Hệ thống lấy nét": "Dual Pixel CMOS AF II (1.053 vùng AI tracking)",
                "Tốc độ chụp": "40 fps (Màn trập điện tử) · 12 fps (Màn trập cơ)",
                "Quay video": "4K 60p (oversample 6K toàn cảm biến) · Full HD 180p · C-Log 3",
                "Kính ngắm & Màn hình": "EVF OLED 3.69M điểm 120Hz · LCD xoay lật 3.15 inch",
                "Pin & Trọng lượng": "Pin LP-E6NH (~760 shot) · 2 khe SD UHS-II · 588g (thân máy)",
            },
            "desc": "Canon EOS R6 Mark II Chính hãng LBM — cỗ máy tốc độ toàn diện cho phóng sự, thể thao, tiệc cưới và sản xuất video chuyên nghiệp.",
        },
        "CN-RF50F18-NEW": {
            "image": "img/products/canon-rf50f18.jpg",
            "highlights": [
                "Ống kính chân dung 'Ngon - Bổ - Rẻ' không thể thiếu trên hệ Canon RF",
                "Nhỏ gọn chỉ 160g, lấy nét gần 30cm (phóng đại 0.25x)",
            ],
            "specs": {
                "Tiêu cự & Khẩu độ": "50mm f/1.8 - f/22",
                "Ngàm tương thích": "Canon RF-mount (Full-Frame & APS-C)",
                "Cấu trúc quang học": "6 thấu kính / 5 nhóm (1 thấu kính PMo phi cầu)",
                "Động cơ lấy nét": "STM êm ái",
                "Đường kính Filter": "43mm",
                "Trọng lượng": "160g",
            },
            "desc": "Canon RF 50mm f/1.8 STM cho chất ảnh sắc nét, xóa phông tự nhiên, tích hợp vòng điều khiển Control Ring tùy chỉnh trực tiếp khẩu/ISO.",
        },
        "NK-Z6II-KIT": {
            "image": "img/products/nikon-z6ii-kit.jpg",
            "highlights": [
                "Combo sẵn Body Full-Frame Nikon Z6 II + Ống kính Z 24-70mm f/4 S sắc nét",
                "Bộ xử lý kép Dual EXPEED 6 · Thân máy hợp kim Magiê kháng thời tiết",
                "2 khe thẻ CFexpress Type B & SD UHS-II",
            ],
            "specs": {
                "Cảm biến": "24.5MP Full-Frame BSI CMOS",
                "Bộ xử lý": "Dual EXPEED 6 (kép)",
                "Ngàm & Lens kèm": "Nikon Z · Nikkor Z 24-70mm f/4 S",
                "Chống rung IBIS": "5 trục trong thân máy",
                "Lấy nét": "Hybrid AF 273 điểm · Eye-Detection người & động vật",
                "Quay video": "4K UHD 60p · Xuất 10-bit N-Log HDMI",
                "Chụp liên tiếp": "14 khung hình/giây",
                "Pin & Thẻ nhớ": "EN-EL15c (sạc USB-C) · 1x CFexpress B + 1x SD UHS-II",
            },
            "desc": "Combo Nikon Z6 II kèm Nikkor Z 24-70mm f/4 S tối ưu chi phí cho người chuyển lên Full-Frame, đáp ứng mọi nhu cầu từ du lịch đến dịch vụ chuyên nghiệp.",
        },
        "PD-SLIDE-LITE-BLK": {
            "image": "img/products/peak-design-slide.jpg",
            "highlights": [
                "Khóa tháo lắp nhanh Anchor Link chịu tải đến 90kg an toàn tuyệt đối",
                "Bản dây nylon 32mm mịn hai mặt, đổi chiều đeo cổ / chéo nhanh 1 chạm",
            ],
            "specs": {
                "Chất liệu": "Nylon dệt mượt chuẩn dây an toàn · Khóa nhôm anodized",
                "Chiều dài điều chỉnh": "99cm - 145cm · Bản rộng 32mm",
                "Tải trọng tối đa": "90kg (hệ Anchor V4)",
                "Phụ kiện đi kèm": "4x Anchor Links V4, Đế gắn tripod Anchor Mount, Khóa lục giác",
            },
            "desc": "Peak Design Slide Lite V3 là dây đeo đa năng nhỏ gọn chuẩn mực cho dòng Mirrorless, thao tác rút gọn/mở rộng độ dài chỉ bằng một ngón tay.",
        },
        "CN-R50V-NEW": {
            "image": "img/products/canon-r50v.jpg",
            "highlights": [
                "Thiết kế 'Video-First' EOS V Series: có đèn Tally REC & ren tripod quay dọc",
                "Quay 4K 60p · 4K 30p oversampled 6K · Canon Log 3 10-bit 4:2:2 chuyên sâu",
                "Siêu nhẹ chỉ 370g, hỗ trợ Livestream USB-C UVC cắm máy tính trực tiếp",
            ],
            "specs": {
                "Cảm biến": "24.2MP APS-C CMOS",
                "Bộ xử lý": "DIGIC X",
                "Ngàm ống kính": "Canon RF / RF-S (chọn Body hoặc Kit Power Zoom 14-30mm)",
                "Hệ thống lấy nét": "Dual Pixel CMOS AF II (4.503 điểm tĩnh / 3.713 vùng video)",
                "Quay video": "4K 30p (6K oversample, không crop) · 4K 60p · Full HD 120p",
                "Profile màu": "Canon Log 3 · XF-AVC S / XF-HEVC S (10-bit 4:2:2)",
                "Màn hình LCD": "Cảm ứng xoay lật đa góc 3.0 inch (1.04M điểm)",
                "Kết nối": "USB-C (Livestream UVC), Micro HDMI, Mic 3.5mm, Tai nghe 3.5mm, Wi-Fi",
                "Trọng lượng": "~370g (thân máy tối giản không EVF chuyên vlog)",
            },
            "desc": "Canon EOS R50 V sinh ra cho Content Creator, TikToker & Vlogger: tích hợp nút quay mặt trước, cần gạt zoom ngay tay cầm và chuẩn màu Canon Log 3 10-bit.",
        },
        "LW-55TS-MULTI": {
            "image": "img/products/laowa-55ts.jpg",
            "highlights": [
                "3 trong 1: Chụp kiến trúc Tilt (±10°) + Shift (±12mm) + Macro phóng đại 1:1",
                "Tương thích cả Full-Frame và Medium Format (Fujifilm GFX)",
                "Vòng xoay 90° / 360° linh hoạt, 15 lá khẩu cho tia sao sắc nét",
            ],
            "specs": {
                "Tiêu cự & Khẩu độ": "55mm f/2.8 - f/22 (15 lá khẩu)",
                "Góc nhìn": "62.7° (Phủ vòng tròn ảnh cực lớn)",
                "Dịch chuyển Shift": "±12mm · Xoay trục Shift 90°",
                "Nghiêng Tilt": "±10° · Xoay ngàm Mount 360°",
                "Tỷ lệ Macro tối đa": "1:1 (Lấy nét gần nhất 27cm)",
                "Cấu trúc quang học": "14 thấu kính / 11 nhóm",
                "Đường kính Filter": "77mm (tích hợp sẵn)",
                "Phiên bản ngàm hỗ trợ": "Sony E · Canon RF · Nikon Z",
            },
            "desc": "Venus Optics Laowa 55mm f/2.8 Tilt-Shift 1X Macro là ống kính độc nhất cho chụp kiến trúc dựng thẳng đường chân trời, chụp sản phẩm xóa méo phối cảnh và cận cảnh 1:1.",
        },
        "DJI-MINI5P-FMC": {
            "image": "img/products/dji-mini5pro.jpg",
            "highlights": [
                "Siêu nhẹ dưới 249g nhưng sở hữu cảm biến lớn CMOS 1 inch 50MP",
                "Tránh vật cản toàn hướng ban đêm nhờ cảm biến LiDAR thế hệ mới",
                "Truyền hình ảnh O4+ xa 20km · Gimbal xoay dọc 225° quay Reels/TikTok",
            ],
            "specs": {
                "Trọng lượng cất cánh": "< 249g (Không cần đăng ký phép nặng)",
                "Cảm biến hình ảnh": "1-inch CMOS 50MP",
                "Ống kính": "24mm f/1.8 (FOV 84°) + Chế độ Med-Tele 48mm",
                "Quay video": "4K/60fps HDR · Slow-motion 4K/120fps 10-bit",
                "Gimbal": "Chống rung 3 trục xoay linh hoạt 225° (True Vertical)",
                "Cảm biến an toàn": "Tránh vật cản đa hướng + LiDAR hoạt động ban đêm",
                "Pin & Truyền dẫn": "36 phút (Standard) / 52 phút (Plus) · DJI O4+ 20km · Bộ nhớ trong 42GB",
            },
            "desc": "Bộ DJI Mini 5 Pro Fly More Combo Plus đi kèm tay cầm tích hợp màn hình DJI RC 2, 3 pin thông minh, hub sạc hai chiều và túi đeo chống sốc chính hãng.",
        },
        "SKIN-X100VI-3M": {
            "image": "img/products/skin-x100vi.jpg",
            "highlights": [
                "Phim 3M Cast cao cấp co giãn ôm khít đường cong body Fujifilm X100VI",
                "Cắt Laser/CNC chuẩn xác từng nút xoay, bóc ra không để lại keo dính",
            ],
            "specs": {
                "Chất liệu": "Vinyl 3M Cast chính hãng dày 0.18mm thoát khí rãnh kim cương",
                "Tùy chọn vân": "Titanium Brushed · Đen nhám Carbon Matrix · Bạc cổ điển",
                "Khả năng bảo vệ": "Chống trầy xước va quẹt nhẹ, tăng độ bám cầm tay",
                "Bộ sản phẩm gồm": "1 bộ miếng dán full body + khăn cồn vệ sinh + nhíp định vị",
            },
            "desc": "Skin 3M bảo vệ thân máy Fujifilm X100VI giúp giữ lớp sơn zin như mới suốt quá trình sử dụng, hỗ trợ dán miễn phí trực tiếp khi mua tại Showroom Shop_Camera.",
        },
        "RC-GR4-MONO": {
            "image": "img/products/ricoh-gr4-mono.jpg",
            "highlights": [
                "Cảm biến APS-C Monochrome 25.7MP chuyên biệt ảnh Đen Trắng (không mảng Bayer)",
                "Tích hợp sẵn Kính lọc Đỏ (Red Contrast Filter) thay cho ND để đẩy tương phản mây/trời",
                "Chống rung 5 trục IBIS 6 stops · Bộ nhớ trong 53GB · Bỏ túi chỉ 262g",
            ],
            "specs": {
                "Cảm biến": "25.7MP APS-C BSI CMOS Đơn sắc (Monochrome)",
                "Bộ xử lý": "GR Engine 7",
                "Ống kính": "GR 18.3mm f/2.8 (tương đương 28mm Full-Frame)",
                "Chống rung": "Shake Reduction (IBIS) 5 trục ~6 stops",
                "Tính năng độc quyền": "Bộ lọc tương phản Đỏ vật lý · Snap Distance Priority",
                "Lưu trữ & Màn hình": "Bộ nhớ trong 53GB + 1x microSD · LCD cảm ứng 3.0 inch",
                "Kích thước & Trọng lượng": "109.4 × 61.1 × 32.7 mm · 262g (gồm pin)",
            },
            "desc": "Ricoh GR IV Monochrome Edition — phiên bản giới hạn sản xuất số lượng ít dành riêng cho tín đồ nhiếp ảnh đường phố Đen Trắng. Liên hệ Hotline 1900 6868 để đặt suất giữ hàng.",
        },
    }

    for sku, data in enrichment.items():
        cur.execute(
            """
            UPDATE products
            SET image_filename = %s,
                highlights_json = %s::jsonb,
                specs = %s::jsonb,
                description = %s
            WHERE sku = %s
            """,
            (
                data["image"],
                json.dumps(data["highlights"], ensure_ascii=False),
                json.dumps(data["specs"], ensure_ascii=False),
                data["desc"],
                sku,
            ),
        )

    # Bổ sung đánh giá mẫu 5 sao cho nhiều loại sản phẩm nổi bật (idempotent)
    extra_reviews = [
        ("CN-R50V-NEW", "Lê Hoàng Phúc", 5, "Quay dọc TikTok không cần đảo khung, Canon Log 3 chỉnh màu rất sạch, Shop tặng kèm thẻ nhớ dùng ngay."),
        ("FJ-XT5-NEW", "Nguyễn Khánh Linh", 5, "Màu bạc ngoài đời đẹp hơn ảnh, cầm chụp Classic Neg cực thích, được nhân viên hướng dẫn setup nút bấm kỹ."),
        ("LW-55TS-MULTI", "Phạm Gia Bảo", 5, "Chọn bản ngàm Sony E chụp nội thất kiến trúc dựng thẳng tường cực chuẩn, vòng tilt-shift xoay chắc tay."),
        ("DJI-MINI5P-FMC", "Đặng Quốc Việt", 5, "Bay tối có LiDAR báo vật cản rất yên tâm, cảm biến 1 inch quay hoàng hôn giữ chi tiết vùng tối tốt."),
        ("SN-2470GM2-NEW", "Võ Minh Nhật", 5, "Ống 24-70 GM II nhẹ hẳn đời đầu, nét căng ngay f/2.8 toàn dải tiêu cự, rất hợp quay wedding."),
        ("CN-R6M2-NEW", "Trần Thúy Vy", 5, "Bắt nét mắt người và động vật cực nhạy, quay 4K60 không crop quá mượt cho job sự kiện."),
        ("NK-Z6II-KIT", "Ngô Thanh Hải", 5, "Combo Z6 II kèm 24-70mm f/4 S chụp phong cảnh Huế chi tiết no màu, kiểm tra máy kỹ càng."),
        ("FJ-35F14-USED", "Lý Thảo Nguyên", 5, "Lens cũ nhưng kính trong veo không mốc rễ, bokeh đặc trưng Fujifilm rất nịnh mắt."),
    ]
    for sku, author, rating, comment in extra_reviews:
        cur.execute("SELECT id FROM products WHERE sku = %s", (sku,))
        prod = cur.fetchone()
        if prod:
            cur.execute(
                """
                INSERT INTO product_reviews (product_id, reviewer_name, rating, comment)
                SELECT %s, %s, %s, %s
                WHERE NOT EXISTS (
                    SELECT 1 FROM product_reviews WHERE product_id = %s AND reviewer_name = %s
                )
                """,
                (prod["id"], author, rating, comment, prod["id"], author),
            )

    _seed_dslrdanang_catalog(cur)


def _seed_dslrdanang_catalog(cur) -> None:
    """Nạp đồng bộ toàn bộ 980 mặt hàng đã phân loại từ dslrdanang.vn kèm thông số, ảnh gallery & video YouTube."""
    pack_path = Path(__file__).resolve().parent / "data" / "dslrdanang_catalog.json.gz"
    if not pack_path.exists():
        return

    cur.execute("SELECT COUNT(*) AS cnt FROM products WHERE video_url <> ''")
    row_cnt = cur.fetchone()
    if row_cnt and int(row_cnt["cnt"]) >= 450:
        return

    with gzip.open(pack_path, "rt", encoding="utf-8") as f:
        catalog = json.load(f)

    # 1. Upsert toàn bộ 12 danh mục chuẩn ngành hàng
    cat_ids: dict[str, int] = {}
    for c in catalog.get("categories", []):
        cur.execute(
            """
            INSERT INTO categories (name, slug, description)
            VALUES (%s, %s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description
            RETURNING id
            """,
            (c["name"], c["slug"], c.get("description", "")),
        )
        cat_ids[c["slug"]] = int(cur.fetchone()["id"])

    # 2. Upsert toàn bộ thương hiệu
    brand_ids: dict[str, int] = {}
    for b in catalog.get("brands", []):
        cur.execute(
            """
            INSERT INTO brands (name, slug, country, description)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (b["name"], b["slug"], b.get("country", ""), f"Phân phối thiết bị {b['name']} chính hãng"),
        )
        brand_ids[b["slug"]] = int(cur.fetchone()["id"])

    # 3. Thu thập SKU/slug đang tồn tại để không va chạm 15 sản phẩm mẫu gốc
    cur.execute("SELECT sku, slug FROM products")
    existing_skus: set[str] = set()
    existing_slugs: set[str] = set()
    for r in cur.fetchall():
        existing_skus.add(str(r["sku"]).upper())
        existing_slugs.add(str(r["slug"]))

    rows_to_insert = []
    prod_meta_for_children: list[dict] = []
    for item in catalog.get("products", []):
        sku = str(item["sku"]).upper()
        if sku in existing_skus:
            sku = f"DSLR-{item['wc_id']}-{sku}"[:50]
        if sku in existing_skus:
            continue

        slug = str(item["slug"])
        if slug in existing_slugs:
            slug = f"{slug[:110]}-{item['wc_id']}"
        existing_skus.add(sku)
        existing_slugs.add(slug)

        rows_to_insert.append(
            (
                sku,
                item["name"],
                slug,
                brand_ids[item["brand_slug"]],
                cat_ids[item["category_slug"]],
                item["product_type"],
                item["condition"],
                item["condition_percent"],
                item["origin_type"],
                item["test_days"],
                item["mount_type"],
                item["price"],
                item["original_price"],
                item["stock"],
                item["warranty_months"],
                item["is_contact_only"],
                item["video_url"],
                item["image_url"],
                json.dumps(item.get("highlights") or [], ensure_ascii=False),
                json.dumps([], ensure_ascii=False),
                json.dumps(item.get("specs") or {}, ensure_ascii=False),
                item.get("description", ""),
            )
        )
        prod_meta_for_children.append(
            {
                "sku": sku,
                "variants": item.get("variants") or [],
                "gallery_urls": item.get("gallery_urls") or [],
            }
        )

    if rows_to_insert:
        cur.executemany(
            """
            INSERT INTO products (
                sku, name, slug, brand_id, category_id, product_type,
                condition, condition_percent, origin_type, test_days,
                mount_type, price, original_price, stock, warranty_months,
                is_contact_only, video_url, image_filename, highlights_json,
                gifts_json, specs, description
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s
            )
            ON CONFLICT (sku) DO NOTHING
            """,
            rows_to_insert,
        )

    cur.execute("SELECT id, sku FROM products")
    sku_to_id = {str(r["sku"]).upper(): int(r["id"]) for r in cur.fetchall()}

    variant_rows = []
    image_rows = []
    cur.execute("SELECT DISTINCT product_id FROM product_images")
    has_gallery = {int(r["product_id"]) for r in cur.fetchall()}

    for meta in prod_meta_for_children:
        pid = sku_to_id.get(meta["sku"])
        if not pid:
            continue
        for v in meta["variants"]:
            variant_rows.append(
                (
                    pid,
                    v["sku"],
                    v["label"],
                    v["mount_code"],
                    v["price"],
                    None,
                    v["stock"],
                    bool(v.get("is_default", False)),
                )
            )
        if pid not in has_gallery and meta["gallery_urls"]:
            for idx, g_url in enumerate(meta["gallery_urls"]):
                image_rows.append((pid, g_url, idx == 0, idx))

    if variant_rows:
        cur.executemany(
            """
            INSERT INTO product_variants (
                product_id, sku, variant_label, mount_code, price, original_price, stock, is_default
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (sku) DO NOTHING
            """,
            variant_rows,
        )

    if image_rows:
        cur.executemany(
            """
            INSERT INTO product_images (product_id, filename, is_primary, sort_order)
            VALUES (%s, %s, %s, %s)
            """,
            image_rows,
        )
