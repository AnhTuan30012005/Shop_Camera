"""Khởi tạo dữ liệu mẫu chuẩn cho Database v2 (17 bảng) phục vụ xác thực nghiệp vụ UC-01..UC-09."""

import json
from datetime import date, timedelta

from werkzeug.security import generate_password_hash


def seed_v2_with_cursor(cur, admin_username: str = "admin", admin_password: str = "Admin@123") -> dict[str, int]:
    """
    Nạp dữ liệu mẫu v2 bằng cursor PostgreSQL có sẵn (hỗ trợ chạy trong bất kỳ schema nào).
    Toàn bộ chuỗi có dấu '%' đều đi qua placeholder %s để đảm bảo an toàn với psycopg.
    """
    # 1. Nhân sự nội bộ: Admin, Kỹ thuật viên, Nhân viên bán hàng
    staff_rows = [
        (admin_username, "admin@shopcamera.vn", generate_password_hash(admin_password), "Quản trị viên Cửa hàng", "admin"),
        ("tech01", "kythuat@shopcamera.vn", generate_password_hash("Tech@123"), "Nguyễn Kỹ Thuật", "technician"),
        ("sale01", "banhang@shopcamera.vn", generate_password_hash("Sale@123"), "Trần Tư Vấn", "staff"),
    ]
    user_ids: dict[str, int] = {}
    for uname, email, phash, fname, role in staff_rows:
        cur.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (username) DO UPDATE SET full_name = EXCLUDED.full_name
            RETURNING id
            """,
            (uname, email, phash, fname, role),
        )
        user_ids[uname] = cur.fetchone()["id"]

    # 2. Cây danh mục 8 nhóm ngành chính + nhóm con
    root_cats = [
        ("Máy ảnh", "may-anh", "Body máy ảnh Mirrorless, DSLR, Compact", 1),
        ("Ống kính", "ong-kinh", "Ống kính chính hãng và hãng thứ ba đa ngàm", 2),
        ("Phụ kiện", "phu-kien", "Bộ chống ẩm, thẻ nhớ, cường lực, túi, pin, đèn", 3),
        ("Skin dán bảo vệ", "skin-dan-bao-ve", "Skin 3M bảo vệ thân máy và ống kính", 4),
        ("Flycam", "flycam", "Thiết bị bay ghi hình DJI", 5),
        ("Action Camera", "action-camera", "Camera hành động chống rung, chống nước", 6),
        ("Gimbal", "gimbal", "Tay cầm chống rung cho máy ảnh và điện thoại", 7),
        ("Micro", "micro", "Micro thu âm không dây", 8),
    ]
    cat_ids: dict[str, int] = {}
    for name, slug, desc, sort_ord in root_cats:
        cur.execute(
            """
            INSERT INTO categories (parent_id, name, slug, description, sort_order)
            VALUES (NULL, %s, %s, %s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (name, slug, desc, sort_ord),
        )
        cat_ids[slug] = cur.fetchone()["id"]

    sub_cats = [
        ("may-anh", "Máy ảnh Mirrorless", "may-anh-mirrorless", 1),
        ("may-anh", "Máy ảnh Cũ / Like New", "may-anh-cu", 2),
        ("ong-kinh", "Ống kính góc rộng & đa dụng", "ong-kinh-da-dung", 1),
        ("ong-kinh", "Ống kính chân dung", "ong-kinh-chan-dung", 2),
        ("skin-dan-bao-ve", "Skin Máy ảnh 3M", "skin-may-anh", 1),
    ]
    for parent_slug, name, slug, sort_ord in sub_cats:
        cur.execute(
            """
            INSERT INTO categories (parent_id, name, slug, sort_order)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (cat_ids[parent_slug], name, slug, sort_ord),
        )
        cat_ids[slug] = cur.fetchone()["id"]

    # 3. Thương hiệu độc lập
    brands_data = [
        ("Canon", "canon", "Nhật Bản", "https://vn.canon/vi/consumer/web/warranty"),
        ("Sony", "sony", "Nhật Bản", "https://www.sony.com.vn/electronics/support/warranty"),
        ("Fujifilm", "fujifilm", "Nhật Bản", "https://fujifilm-x.com/vi-vn/support/"),
        ("Nikon", "nikon", "Nhật Bản", "https://www.nikon.com.vn/warranty"),
        ("Sigma", "sigma", "Nhật Bản", "https://www.sigma-global.com/"),
        ("Laowa", "laowa", "Trung Quốc", "https://www.venuslens.net/"),
        ("Ricoh", "ricoh", "Nhật Bản", "https://www.ricoh-imaging.co.jp/"),
        ("DJI", "dji", "Trung Quốc", "https://www.dji.com/service"),
        ("Lexar", "lexar", "Mỹ", "https://www.lexar.com/warranty/"),
        ("3M Skin Custom", "3m-skin", "Việt Nam", ""),
    ]
    brand_ids: dict[str, int] = {}
    for name, slug, country, wurl in brands_data:
        cur.execute(
            """
            INSERT INTO brands (name, slug, country, official_warranty_url)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (name, slug, country, wurl),
        )
        brand_ids[slug] = cur.fetchone()["id"]

    # 4. Chuẩn Ngàm chuẩn hóa
    mounts_data = [
        ("sony-e", "Sony E", "sony"),
        ("canon-rf", "Canon RF", "canon"),
        ("nikon-z", "Nikon Z", "nikon"),
        ("fuji-x", "Fujifilm X", "fujifilm"),
        ("l-mount", "L-Mount", "sigma"),
        ("universal", "Universal", None),
    ]
    mount_ids: dict[str, int] = {}
    for code, name, bslug in mounts_data:
        cur.execute(
            """
            INSERT INTO camera_mounts (code, name, brand_id)
            VALUES (%s, %s, %s)
            ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (code, name, brand_ids[bslug] if bslug else None),
        )
        mount_ids[code] = cur.fetchone()["id"]

    # 5. Phụ kiện vật lý dùng làm Quà tặng kèm (trừ kho thật)
    acc_gifts = [
        ("Bộ vệ sinh & chống ẩm cơ bản", "gift-bo-chong-am", "ACC-GIFT-CHONGAM", "Bộ chống ẩm 180k", 180_000, 30),
        ("Miếng dán cường lực màn hình máy ảnh", "gift-cuong-luc", "ACC-GIFT-CLUC", "Cường lực JJC", 100_000, 50),
        ("Túi Canvas bảo vệ máy ảnh", "gift-tui-canvas", "ACC-GIFT-TUI", "Túi Canvas Shop", 290_000, 25),
    ]
    gift_variant_ids: dict[str, int] = {}
    for pname, pslug, sku, vlabel, price, stock in acc_gifts:
        cur.execute(
            """
            INSERT INTO products (
                category_id, brand_id, default_mount_id, name, slug,
                product_type, origin_type, default_warranty_months, test_window_days
            ) VALUES (%s, %s, %s, %s, %s, 'accessory', 'official_new', 0, 15)
            RETURNING id
            """,
            (cat_ids["phu-kien"], brand_ids["3m-skin"], mount_ids["universal"], pname, pslug),
        )
        apid = cur.fetchone()["id"]
        cur.execute(
            """
            INSERT INTO product_variants (product_id, sku, variant_label, mount_id, price, stock_qty)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (apid, sku, vlabel, mount_ids["universal"], price, stock),
        )
        gift_variant_ids[sku] = cur.fetchone()["id"]

    # 6. Hộp Quà tặng kèm chuẩn như dslrdanang (BR-02)
    cur.execute(
        """
        INSERT INTO gift_boxes (name, description)
        VALUES (%s, %s)
        RETURNING id
        """,
        ("Bộ quà tặng Máy ảnh Mới Chính hãng", "Quà vật lý + ưu đãi review 5 sao + vệ sinh trọn đời cho chủ đầu tiên"),
    )
    cam_gift_box_id = cur.fetchone()["id"]

    gift_items = [
        ("physical_sku", gift_variant_ids["ACC-GIFT-CHONGAM"], "Bộ chống ẩm (Hộp + Hạt hút ẩm)", 180_000, 1),
        ("physical_sku", gift_variant_ids["ACC-GIFT-CLUC"], "Dán cường lực màn hình", 100_000, 1),
        ("physical_sku", gift_variant_ids["ACC-GIFT-TUI"], "Túi Canvas đựng máy", 290_000, 1),
        ("voucher", None, "Giảm 50.000đ khi review Google Maps tại showroom", 50_000, 1),
        ("service_perk", None, "Vệ sinh cảm biến & cân nét miễn phí trọn đời (chủ sở hữu đầu tiên)", 0, 1),
    ]
    for itype, linked_vid, title, ref_val, qty in gift_items:
        cur.execute(
            """
            INSERT INTO gift_box_items (gift_box_id, item_type, linked_variant_id, title, reference_value, quantity)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (cam_gift_box_id, itype, linked_vid, title, ref_val, qty),
        )

    # 7. Sản phẩm đa biến thể:
    # A) Canon EOS R50 V (Body Only vs + Kit 14-30mm) + Gift Box
    cur.execute(
        """
        INSERT INTO products (
            category_id, brand_id, default_mount_id, gift_box_id,
            name, slug, product_type, origin_type,
            short_highlights, specs, description,
            default_warranty_months, test_window_days
        ) VALUES (
            %s, %s, %s, %s,
            %s, 'canon-eos-r50-v', 'body', 'official_new',
            %s::jsonb, %s::jsonb, %s,
            24, 15
        ) RETURNING id
        """,
        (
            cat_ids["may-anh-mirrorless"],
            brand_ids["canon"],
            mount_ids["canon-rf"],
            cam_gift_box_id,
            "Canon EOS R50 V (Chính Hãng LBM)",
            json.dumps(["Quay 4K 60fps 10-bit C-Log 3", "Màn hình xoay lật Vlogger", "Bảo hành chính hãng 24 tháng"], ensure_ascii=False),
            json.dumps({"sensor": "APS-C 24.2MP", "mount": "Canon RF", "video": "4K 60fps", "weight_g": 370}, ensure_ascii=False),
            "Máy ảnh chuyên quay vlog & chụp du lịch thế hệ mới của Canon.",
        ),
    )
    p_r50v = cur.fetchone()["id"]
    cur.execute(
        """
        INSERT INTO product_variants (product_id, sku, variant_label, mount_id, bundle_option, color_or_pattern, price, original_price, stock_qty)
        VALUES
            (%s, 'CN-R50V-BODY', 'Body Only (Đen)', %s, 'Body Only', 'Đen', 19500000, 21000000, 4),
            (%s, 'CN-R50V-KIT1430', 'Kèm Kit RF-S 14-30mm PZ (Đen)', %s, '+ Kit 14-30mm', 'Đen', 24800000, 26500000, 2)
        RETURNING id
        """,
        (p_r50v, mount_ids["canon-rf"], p_r50v, mount_ids["canon-rf"]),
    )

    # B) Sony A7 III (Cũ 98% - Bao test 30 ngày + Serial + Shot count + Ngưỡng 200k shot)
    cur.execute(
        """
        INSERT INTO products (
            category_id, brand_id, default_mount_id, gift_box_id,
            name, slug, product_type, origin_type,
            specs, description, default_warranty_months, test_window_days
        ) VALUES (
            %s, %s, %s, NULL,
            %s, 'sony-a7-iii-cu-98', 'body', 'used',
            %s::jsonb, %s, 6, 30
        ) RETURNING id
        """,
        (
            cat_ids["may-anh-cu"],
            brand_ids["sony"],
            mount_ids["sony-e"],
            "Sony Alpha A7 III Body (Cũ 98% · Bao test 30 ngày)",
            json.dumps({"sensor": "Full-Frame 24.2MP", "mount": "Sony E", "max_warranty_shots": 200000}, ensure_ascii=False),
            "Máy cũ tuyển chọn đẹp 98%, bao test 1 đổi 1 hoặc hoàn tiền 100% trong 30 ngày.",
        ),
    )
    p_a7m3_used = cur.fetchone()["id"]
    cur.execute(
        """
        INSERT INTO product_variants (product_id, sku, variant_label, mount_id, condition_percent, price, original_price, stock_qty)
        VALUES (%s, 'SN-A7M3-USED-01', %s, %s, 98, 26500000, 34900000, 1)
        RETURNING id
        """,
        (p_a7m3_used, "Cũ 98% · 12.450 Shot (Fullbox)", mount_ids["sony-e"]),
    )
    var_a7m3_used = cur.fetchone()["id"]

    cur.execute(
        """
        INSERT INTO inventory_units (
            variant_id, serial_number, origin_type, shutter_count_initial,
            sensor_size, max_warranty_shots, cosmetic_note, status
        ) VALUES (%s, 'SN-A7M3-88421', 'used', 12450, 'full_frame', 200000, %s, 'in_stock')
        RETURNING id
        """,
        (var_a7m3_used, "Ngoại hình 98%, cảm biến sạch không điểm chết"),
    )

    # C) Ống kính hãng thứ 3 Sigma 24-70mm f/2.8 DG DN II — Đa ngàm có giá & tồn kho riêng!
    cur.execute(
        """
        INSERT INTO products (
            category_id, brand_id, default_mount_id,
            name, slug, product_type, origin_type, specs, description,
            default_warranty_months, test_window_days
        ) VALUES (
            %s, %s, NULL,
            'Sigma 24-70mm f/2.8 DG DN II Art', 'sigma-24-70-dg-dn-ii-art', 'lens', 'official_new',
            %s::jsonb, 'Ống kính zoom đa dụng khẩu lớn f/2.8 thế hệ II với phiên bản cho từng ngàm.',
            12, 15
        ) RETURNING id
        """,
        (
            cat_ids["ong-kinh-da-dung"],
            brand_ids["sigma"],
            json.dumps({"focal_length": "24-70mm", "aperture": "f/2.8", "filter_mm": 82}, ensure_ascii=False),
        ),
    )
    p_sigma = cur.fetchone()["id"]
    cur.execute(
        """
        INSERT INTO product_variants (product_id, sku, variant_label, mount_id, price, original_price, stock_qty)
        VALUES
            (%s, 'SG-2470II-E', 'Ngàm Sony E', %s, 29900000, 31500000, 3),
            (%s, 'SG-2470II-L', 'Ngàm L-Mount (Leica / Lumix)', %s, 28900000, 31000000, 2)
        """,
        (p_sigma, mount_ids["sony-e"], p_sigma, mount_ids["l-mount"]),
    )

    # D) Skin 3M Bảo vệ Sony A7 IV (nhiều họa tiết 3M)
    cur.execute(
        """
        INSERT INTO products (
            category_id, brand_id, default_mount_id,
            name, slug, product_type, origin_type, specs, description,
            default_warranty_months, test_window_days
        ) VALUES (
            %s, %s, %s,
            'Skin dán bảo vệ 3M cho Sony Alpha A7 IV', 'skin-3m-sony-a7-iv', 'skin', 'official_new',
            %s::jsonb, 'Chất liệu 3M nhập khẩu, không để lại keo khi bóc.',
            0, 15
        ) RETURNING id
        """,
        (
            cat_ids["skin-may-anh"],
            brand_ids["3m-skin"],
            mount_ids["sony-e"],
            json.dumps({"material": "3M Film", "target_model": "Sony A7 IV"}, ensure_ascii=False),
        ),
    )
    p_skin = cur.fetchone()["id"]
    for code, label, qty in [
        ("BLKMAT", "Black Matrix", 10),
        ("CAMODK", "Camo Đen", 8),
        ("MAMBARD", "Mamba Đỏ", 6),
        ("NORDIC", "Nordic Bạc", 5),
    ]:
        cur.execute(
            """
            INSERT INTO product_variants (product_id, sku, variant_label, color_or_pattern, price, stock_qty)
            VALUES (%s, %s, %s, %s, 450000, %s)
            """,
            (p_skin, f"SKIN-A7M4-{code}", f"Họa tiết 3M - {label}", label, qty),
        )

    # E) Sản phẩm "Liên hệ đặt hàng" (giá 0đ, is_contact_only = TRUE)
    cur.execute(
        """
        INSERT INTO products (
            category_id, brand_id, default_mount_id,
            name, slug, product_type, origin_type, is_contact_only,
            default_warranty_months, test_window_days
        ) VALUES (
            %s, %s, %s,
            'Ricoh GR IV Monochrome (Đặt hàng trước)', 'ricoh-gr-iv-monochrome', 'body', 'official_new',
            TRUE, 12, 15
        ) RETURNING id
        """,
        (cat_ids["may-anh-mirrorless"], brand_ids["ricoh"], mount_ids["universal"]),
    )
    p_ricoh = cur.fetchone()["id"]
    cur.execute(
        """
        INSERT INTO product_variants (product_id, sku, variant_label, price, stock_qty)
        VALUES (%s, 'RC-GR4-MONO', 'Bản giới hạn (Liên hệ đặt hàng)', 0, 0)
        """,
        (p_ricoh,),
    )

    # 8. Khách hàng + Serial đã bán + Đơn hàng hoàn tất (có dòng quà tặng 0đ)
    cur.execute(
        """
        INSERT INTO customers (full_name, phone, email, default_address, is_verified_buyer)
        VALUES ('Nguyễn Minh Khôi', '0912345678', 'khoi@example.com', '192 Điện Biên Phủ, Đà Nẵng', TRUE)
        RETURNING id
        """
    )
    cust_id = cur.fetchone()["id"]

    # Gán biến thể Body Only của R50V đã bán 1 chiếc cho khách Khôi
    cur.execute("SELECT id FROM product_variants WHERE sku = 'CN-R50V-BODY'")
    var_r50v_id = cur.fetchone()["id"]

    today = date.today()
    cur.execute(
        """
        INSERT INTO inventory_units (
            variant_id, serial_number, origin_type, shutter_count_initial,
            sensor_size, max_warranty_shots, status, first_owner_customer_id,
            test_swap_end_at, warranty_start_at, warranty_end_at
        ) VALUES (
            %s, 'CN-R50V-SOLD-001', 'official_new', 0, 'crop', 100000, 'sold',
            %s, %s, %s, %s
        ) RETURNING id
        """,
        (
            var_r50v_id,
            cust_id,
            today + timedelta(days=15),
            today,
            today + timedelta(days=24 * 30),
        ),
    )
    sold_unit_id = cur.fetchone()["id"]

    cur.execute(
        """
        INSERT INTO orders (
            order_code, customer_id, customer_name, phone, email,
            delivery_method, shipping_address, payment_method, payment_status,
            order_status, subtotal, shipping_fee, trade_in_credit, deposit_amount, total_amount
        ) VALUES (
            'CAM-V2-0001', %s, 'Nguyễn Minh Khôi', '0912345678', 'khoi@example.com',
            'pickup_showroom', 'Nhận & test tại showroom', 'bank_transfer', 'paid',
            'Hoàn tất', 19500000, 0, 0, 0, 19500000
        ) RETURNING id
        """,
        (cust_id,),
    )
    ord_id = cur.fetchone()["id"]

    # Dòng chính + Dòng quà tặng vật lý 0đ (BR-02)
    cur.execute(
        """
        INSERT INTO order_items (
            order_id, variant_id, inventory_unit_id, product_name_snapshot,
            variant_label_snapshot, serial_snapshot, unit_price, quantity, is_gift, warranty_months
        ) VALUES
            (%s, %s, %s, 'Canon EOS R50 V (Chính Hãng LBM)', 'Body Only (Đen)', 'CN-R50V-SOLD-001', 19500000, 1, FALSE, 24),
            (%s, %s, NULL, 'Bộ vệ sinh & chống ẩm cơ bản', 'Bộ chống ẩm 180k', '', 0, 1, TRUE, 0)
        """,
        (ord_id, var_r50v_id, sold_unit_id, ord_id, gift_variant_ids["ACC-GIFT-CHONGAM"]),
    )

    cur.execute(
        """
        INSERT INTO payment_transactions (order_id, method, amount, bank_ref_code, status)
        VALUES (%s, 'bank_transfer', 19500000, 'TCB-979779-001', 'verified')
        """,
        (ord_id,),
    )

    # 9. Phiếu tiếp nhận RMA (UC-07, BR-06)
    cur.execute(
        """
        INSERT INTO service_tickets (
            ticket_code, customer_id, inventory_unit_id, assigned_tech_id,
            device_name, ticket_type, reported_issue, shutter_count_at_checkin,
            received_accessories_json, status
        ) VALUES (
            'RMA-2026-0001', %s, %s, %s,
            'Canon EOS R50 V (Chính Hãng LBM)', 'free_cleaning_focus',
            'Khách chủ sở hữu đầu tiên vệ sinh cảm biến định kỳ', 3200,
            %s::jsonb, 'diagnosing'
        )
        """,
        (
            cust_id,
            sold_unit_id,
            user_ids["tech01"],
            json.dumps(["Pin zin LP-E17 (ký nhận để test)"], ensure_ascii=False),
        ),
    )

    # 10. Yêu cầu Thu cũ Đổi mới của khách mua tại shop -> trừ 15% (UC-08, BR-07)
    cur.execute(
        """
        INSERT INTO trade_in_requests (
            request_code, customer_id, device_name, serial_number,
            bought_at_shop, shutter_count, cosmetic_grade,
            reference_market_price, deduction_rate, offered_price, status
        ) VALUES (
            'TI-2026-0001', %s, 'Canon EOS R50 V', 'CN-R50V-SOLD-001',
            TRUE, 3200, %s, 18000000, 0.15, 15300000, 'inspected'
        )
        """,
        (cust_id, "Đẹp 99%"),
    )

    return {
        "categories": len(cat_ids),
        "brands": len(brand_ids),
        "mounts": len(mount_ids),
        "gift_box_id": cam_gift_box_id,
        "order_id": ord_id,
    }
