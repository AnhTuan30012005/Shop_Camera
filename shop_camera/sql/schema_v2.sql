-- =============================================================================
-- Schema CSDL PostgreSQL thuần v2.0 cho hệ thống Shop_Camera
-- Ánh xạ trực tiếp từ đặc tả nghiệp vụ UC-01..UC-09 & BR-01..BR-07
-- Không sử dụng ORM; khóa chặt toàn vẹn dữ liệu bằng CHECK, FK, UNIQUE và INDEX
-- =============================================================================

-- 1. Tài khoản vận hành nội bộ (Admin / Kỹ thuật viên / Nhân viên bán hàng)
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'staff'
        CHECK (role IN ('admin', 'technician', 'staff')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Cây danh mục 8 nhóm ngành hàng (tách biệt hoàn toàn khỏi Tên Hãng và Ngàm)
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    parent_id INTEGER REFERENCES categories(id) ON DELETE RESTRICT,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_categories_parent ON categories (parent_id, sort_order);

-- 3. Thương hiệu độc lập (Canon, Sony, Nikon, Sigma, Tamron, Lexar, Godox...)
CREATE TABLE IF NOT EXISTS brands (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) UNIQUE NOT NULL,
    slug VARCHAR(80) UNIQUE NOT NULL,
    country VARCHAR(60) DEFAULT '',
    official_warranty_url VARCHAR(255) DEFAULT '',
    description TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Chuẩn Ngàm ống kính / thân máy chuẩn hóa (tránh sai chính tả & trùng lặp)
CREATE TABLE IF NOT EXISTS camera_mounts (
    id SERIAL PRIMARY KEY,
    code VARCHAR(40) UNIQUE NOT NULL,
    name VARCHAR(80) UNIQUE NOT NULL,
    brand_id INTEGER REFERENCES brands(id) ON DELETE SET NULL,
    description TEXT DEFAULT ''
);

-- 5. Hộp quà tặng kèm theo sản phẩm (BR-02)
CREATE TABLE IF NOT EXISTS gift_boxes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    description TEXT DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Dòng sản phẩm lõi (Product Family)
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE RESTRICT,
    default_mount_id INTEGER REFERENCES camera_mounts(id) ON DELETE RESTRICT,
    gift_box_id INTEGER REFERENCES gift_boxes(id) ON DELETE SET NULL,
    name VARCHAR(220) NOT NULL,
    slug VARCHAR(240) UNIQUE NOT NULL,
    product_type VARCHAR(20) NOT NULL
        CHECK (product_type IN ('body', 'kit', 'lens', 'drone', 'action_cam', 'gimbal', 'mic', 'skin', 'accessory')),
    origin_type VARCHAR(20) NOT NULL DEFAULT 'official_new'
        CHECK (origin_type IN ('official_new', 'imported_new', 'used')),
    short_highlights JSONB NOT NULL DEFAULT '[]'::jsonb,
    specs JSONB NOT NULL DEFAULT '{}'::jsonb,
    description TEXT DEFAULT '',
    default_warranty_months INTEGER NOT NULL DEFAULT 12 CHECK (default_warranty_months >= 0),
    test_window_days INTEGER NOT NULL DEFAULT 15 CHECK (test_window_days IN (0, 15, 30)),
    is_contact_only BOOLEAN NOT NULL DEFAULT FALSE,
    is_published BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_catalog
    ON products (category_id, brand_id, product_type, origin_type, is_published);

-- 7. Biến thể sản phẩm (Body Only vs Kit, từng Ngàm của Lens hãng thứ 3, 41 họa tiết Skin 3M)
CREATE TABLE IF NOT EXISTS product_variants (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    sku VARCHAR(60) UNIQUE NOT NULL,
    variant_label VARCHAR(160) NOT NULL,
    mount_id INTEGER REFERENCES camera_mounts(id) ON DELETE RESTRICT,
    bundle_option VARCHAR(80) DEFAULT '',
    color_or_pattern VARCHAR(80) DEFAULT '',
    condition_percent INTEGER NOT NULL DEFAULT 100 CHECK (condition_percent BETWEEN 50 AND 100),
    price INTEGER NOT NULL CHECK (price >= 0),
    original_price INTEGER CHECK (original_price IS NULL OR original_price >= price),
    stock_qty INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_variants_lookup
    ON product_variants (product_id, mount_id, is_active, price);

-- 8. Chi tiết từng món trong Hộp quà tặng (quà vật lý trừ kho / voucher / đặc quyền dịch vụ)
CREATE TABLE IF NOT EXISTS gift_box_items (
    id SERIAL PRIMARY KEY,
    gift_box_id INTEGER NOT NULL REFERENCES gift_boxes(id) ON DELETE CASCADE,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN ('physical_sku', 'voucher', 'service_perk')),
    linked_variant_id INTEGER REFERENCES product_variants(id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    reference_value INTEGER NOT NULL DEFAULT 0 CHECK (reference_value >= 0),
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    CONSTRAINT chk_gift_physical_requires_variant
        CHECK (item_type <> 'physical_sku' OR linked_variant_id IS NOT NULL)
);

-- 9. Thư viện ảnh sản phẩm và ảnh riêng theo biến thể/họa tiết
CREATE TABLE IF NOT EXISTS product_images (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    variant_id INTEGER REFERENCES product_variants(id) ON DELETE SET NULL,
    image_url VARCHAR(255) NOT NULL,
    alt_text VARCHAR(200) DEFAULT '',
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order INTEGER NOT NULL DEFAULT 0
);

-- 10. Khách hàng (Guest Checkout vẫn định danh qua SĐT để theo dõi chủ đầu tiên & ưu đãi -15% thu cũ)
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) UNIQUE NOT NULL,
    email VARCHAR(120) DEFAULT '',
    password_hash VARCHAR(255),
    default_address VARCHAR(255) DEFAULT '',
    is_verified_buyer BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers (phone);

-- 11. Quản lý cá thể thiết bị theo Serial Number, Shot Count & Hạn bao test/bảo hành (BR-03, BR-04, BR-05)
CREATE TABLE IF NOT EXISTS inventory_units (
    id SERIAL PRIMARY KEY,
    variant_id INTEGER NOT NULL REFERENCES product_variants(id) ON DELETE CASCADE,
    serial_number VARCHAR(80) UNIQUE NOT NULL,
    origin_type VARCHAR(20) NOT NULL DEFAULT 'official_new'
        CHECK (origin_type IN ('official_new', 'imported_new', 'used')),
    shutter_count_initial INTEGER CHECK (shutter_count_initial IS NULL OR shutter_count_initial >= 0),
    sensor_size VARCHAR(20) NOT NULL DEFAULT ''
        CHECK (sensor_size IN ('', 'crop', 'full_frame', 'medium_format')),
    max_warranty_shots INTEGER CHECK (max_warranty_shots IS NULL OR max_warranty_shots > 0),
    cosmetic_note TEXT DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'in_stock'
        CHECK (status IN ('in_stock', 'reserved', 'sold', 'in_service', 'returned', 'scrapped')),
    first_owner_customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
    test_swap_end_at DATE,
    warranty_start_at DATE,
    warranty_end_at DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_inventory_units_status
    ON inventory_units (variant_id, status);

-- 12. Đơn hàng (hỗ trợ Guest Checkout, giao hàng / nhận showroom, cấn trừ thu cũ)
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_code VARCHAR(32) UNIQUE NOT NULL,
    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
    customer_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(120) DEFAULT '',
    delivery_method VARCHAR(20) NOT NULL DEFAULT 'pickup_showroom'
        CHECK (delivery_method IN ('pickup_showroom', 'ghtk', 'viettel_post')),
    shipping_address VARCHAR(255) NOT NULL,
    payment_method VARCHAR(30) NOT NULL DEFAULT 'cod'
        CHECK (payment_method IN ('cod', 'bank_transfer', 'installment_0', 'deposit_store')),
    payment_status VARCHAR(20) NOT NULL DEFAULT 'unpaid'
        CHECK (payment_status IN ('unpaid', 'pending_verify', 'paid', 'refunded')),
    order_status VARCHAR(30) NOT NULL DEFAULT 'Chờ xác nhận'
        CHECK (order_status IN ('Chờ xác nhận', 'Đã giữ máy', 'Đang giao', 'Hoàn tất', 'Đã huỷ')),
    subtotal INTEGER NOT NULL CHECK (subtotal >= 0),
    shipping_fee INTEGER NOT NULL DEFAULT 0 CHECK (shipping_fee >= 0),
    trade_in_credit INTEGER NOT NULL DEFAULT 0 CHECK (trade_in_credit >= 0),
    deposit_amount INTEGER NOT NULL DEFAULT 0 CHECK (deposit_amount >= 0),
    total_amount INTEGER NOT NULL CHECK (total_amount >= 0),
    note TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orders_status_phone ON orders (order_status, phone);

-- 13. Chi tiết đơn hàng (kèm dòng quà tặng vật lý is_gift = TRUE, đơn giá = 0đ theo BR-02)
CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    variant_id INTEGER NOT NULL REFERENCES product_variants(id) ON DELETE RESTRICT,
    inventory_unit_id INTEGER REFERENCES inventory_units(id) ON DELETE SET NULL,
    product_name_snapshot VARCHAR(220) NOT NULL,
    variant_label_snapshot VARCHAR(160) NOT NULL,
    serial_snapshot VARCHAR(80) DEFAULT '',
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    is_gift BOOLEAN NOT NULL DEFAULT FALSE,
    gift_note VARCHAR(255) DEFAULT '',
    warranty_months INTEGER NOT NULL DEFAULT 12 CHECK (warranty_months >= 0),
    CONSTRAINT chk_gift_zero_price CHECK (NOT is_gift OR unit_price = 0)
);

-- 14. Lịch sử chuyển trạng thái đơn hàng
CREATE TABLE IF NOT EXISTS order_status_history (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    status VARCHAR(30) NOT NULL,
    note TEXT DEFAULT '',
    changed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    changed_by_label VARCHAR(60) NOT NULL DEFAULT 'system',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 15. Giao dịch thanh toán (COD, VietQR chuyển khoản, Trả góp 0%)
CREATE TABLE IF NOT EXISTS payment_transactions (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    method VARCHAR(30) NOT NULL
        CHECK (method IN ('cod', 'bank_transfer', 'installment_0', 'deposit_store')),
    amount INTEGER NOT NULL CHECK (amount >= 0),
    bank_ref_code VARCHAR(80) DEFAULT '',
    installment_provider VARCHAR(60) DEFAULT '',
    installment_months INTEGER CHECK (installment_months IS NULL OR installment_months IN (3, 6, 9, 12)),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'verified', 'failed', 'refunded')),
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 16. Phiếu Tiếp nhận Bảo hành / Sửa chữa / Vệ sinh (RMA — UC-06, UC-07, BR-06)
CREATE TABLE IF NOT EXISTS service_tickets (
    id SERIAL PRIMARY KEY,
    ticket_code VARCHAR(32) UNIQUE NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    inventory_unit_id INTEGER REFERENCES inventory_units(id) ON DELETE SET NULL,
    assigned_tech_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    external_serial_number VARCHAR(80) DEFAULT '',
    device_name VARCHAR(200) NOT NULL,
    ticket_type VARCHAR(30) NOT NULL
        CHECK (ticket_type IN ('warranty_swap_15_30', 'manufacturer_warranty', 'paid_repair', 'free_cleaning_focus')),
    reported_issue TEXT NOT NULL,
    shutter_count_at_checkin INTEGER CHECK (shutter_count_at_checkin IS NULL OR shutter_count_at_checkin >= 0),
    rejection_reason VARCHAR(255) DEFAULT '',
    received_accessories_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    estimated_cost INTEGER NOT NULL DEFAULT 0 CHECK (estimated_cost >= 0),
    status VARCHAR(30) NOT NULL DEFAULT 'received'
        CHECK (status IN ('received', 'diagnosing', 'waiting_parts', 'repairing', 'ready_for_pickup', 'completed', 'unclaimed_expired')),
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notified_ready_at TIMESTAMPTZ,
    storage_deadline_at TIMESTAMPTZ,
    picked_up_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_service_tickets_lookup
    ON service_tickets (ticket_code, customer_id, status);

-- 17. Yêu cầu Định giá & Thu cũ Đổi mới (Trade-In — UC-08, BR-07)
CREATE TABLE IF NOT EXISTS trade_in_requests (
    id SERIAL PRIMARY KEY,
    request_code VARCHAR(32) UNIQUE NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    device_name VARCHAR(200) NOT NULL,
    serial_number VARCHAR(80) DEFAULT '',
    bought_at_shop BOOLEAN NOT NULL DEFAULT FALSE,
    shutter_count INTEGER CHECK (shutter_count IS NULL OR shutter_count >= 0),
    cosmetic_grade VARCHAR(40) DEFAULT '',
    reference_market_price INTEGER NOT NULL CHECK (reference_market_price >= 0),
    deduction_rate NUMERIC(4,2) NOT NULL CHECK (deduction_rate BETWEEN 0.00 AND 0.90),
    offered_price INTEGER NOT NULL CHECK (offered_price >= 0),
    target_order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending_quote'
        CHECK (status IN ('pending_quote', 'inspected', 'accepted', 'rejected')),
    inspector_note TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
