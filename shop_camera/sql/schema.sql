-- Schema CSDL PostgreSQL thuần cho hệ thống Shop_Camera
-- Không sử dụng ORM; toàn bộ truy vấn sử dụng SQL tham số hóa qua psycopg

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'admin' CHECK (role IN ('admin', 'staff')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS brands (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) UNIQUE NOT NULL,
    slug VARCHAR(80) UNIQUE NOT NULL,
    country VARCHAR(60) DEFAULT '',
    description TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) UNIQUE NOT NULL,
    slug VARCHAR(80) UNIQUE NOT NULL,
    description TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    slug VARCHAR(220) UNIQUE NOT NULL,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE RESTRICT,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    product_type VARCHAR(20) NOT NULL CHECK (product_type IN ('body', 'lens', 'combo', 'accessory')),
    condition VARCHAR(10) NOT NULL CHECK (condition IN ('new', 'used')),
    condition_percent INTEGER NOT NULL DEFAULT 100 CHECK (condition_percent BETWEEN 50 AND 100),
    mount_type VARCHAR(40) NOT NULL DEFAULT 'Universal',
    price INTEGER NOT NULL CHECK (price >= 10000),
    original_price INTEGER CHECK (original_price IS NULL OR original_price >= price),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    warranty_months INTEGER NOT NULL DEFAULT 12 CHECK (warranty_months >= 0),
    specs JSONB NOT NULL DEFAULT '{}'::jsonb,
    description TEXT DEFAULT '',
    image_filename VARCHAR(255) DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_filter
    ON products (product_type, condition, mount_type, brand_id, category_id, is_active);

CREATE TABLE IF NOT EXISTS product_images (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS product_units (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    serial_number VARCHAR(80) UNIQUE NOT NULL,
    shutter_count INTEGER CHECK (shutter_count IS NULL OR shutter_count >= 0),
    cosmetic_note TEXT DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'available'
        CHECK (status IN ('available', 'reserved', 'sold')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_product_units_avail
    ON product_units (product_id, status);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_code VARCHAR(32) UNIQUE NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(120) DEFAULT '',
    delivery_method VARCHAR(20) NOT NULL DEFAULT 'ship' CHECK (delivery_method IN ('ship', 'pickup')),
    shipping_address VARCHAR(255) NOT NULL,
    payment_method VARCHAR(30) NOT NULL DEFAULT 'cod' CHECK (payment_method IN ('cod', 'bank_transfer', 'deposit_store')),
    subtotal INTEGER NOT NULL CHECK (subtotal >= 0),
    shipping_fee INTEGER NOT NULL DEFAULT 0 CHECK (shipping_fee >= 0),
    deposit_amount INTEGER NOT NULL DEFAULT 0 CHECK (deposit_amount >= 0),
    total_amount INTEGER NOT NULL CHECK (total_amount >= 0),
    note TEXT DEFAULT '',
    status VARCHAR(30) NOT NULL DEFAULT 'Chờ xác nhận'
        CHECK (status IN ('Chờ xác nhận', 'Đã giữ máy', 'Đang giao', 'Hoàn tất', 'Đã huỷ')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    unit_id INTEGER REFERENCES product_units(id) ON DELETE SET NULL,
    product_name_snapshot VARCHAR(200) NOT NULL,
    serial_snapshot VARCHAR(80) DEFAULT '',
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    warranty_months INTEGER NOT NULL DEFAULT 12
);

CREATE TABLE IF NOT EXISTS order_status_history (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    status VARCHAR(30) NOT NULL,
    note TEXT DEFAULT '',
    changed_by VARCHAR(60) DEFAULT 'system',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS warranties (
    id SERIAL PRIMARY KEY,
    warranty_code VARCHAR(40) UNIQUE NOT NULL,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    order_item_id INTEGER NOT NULL REFERENCES order_items(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    serial_number VARCHAR(80) NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    customer_phone VARCHAR(15) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'expired', 'void')),
    note TEXT DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_warranties_lookup
    ON warranties (serial_number, customer_phone);
