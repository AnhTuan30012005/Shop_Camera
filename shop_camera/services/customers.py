"""Nghiệp vụ Khách hàng: Đăng ký, Đăng nhập, Sổ địa chỉ hành chính, Lịch sử đơn & Quản trị CRM."""

from typing import Any

from flask import current_app, has_app_context
from werkzeug.security import check_password_hash, generate_password_hash

from shop_camera.db import execute_sql, fetch_all, fetch_one, get_conn


class CustomerError(ValueError):
    """Lỗi nghiệp vụ tài khoản khách hàng."""


def _public_customer(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if not row:
        return None
    return {
        "id": int(row["id"]),
        "full_name": row["full_name"],
        "phone": row["phone"],
        "email": row["email"],
        "is_active": bool(row.get("is_active", True)),
        "created_at": row.get("created_at"),
    }


def register_customer(
    *,
    full_name: str,
    phone: str,
    email: str,
    password: str,
) -> dict[str, Any]:
    """Đăng ký tài khoản khách hàng mới, kiểm tra trùng SĐT hoặc Email."""
    clean_name = (full_name or "").strip()
    clean_phone = (phone or "").strip()
    clean_email = (email or "").strip().lower()
    if not clean_name or not clean_phone or not clean_email or len(password or "") < 6:
        raise CustomerError("Vui lòng nhập đầy đủ họ tên, SĐT, email và mật khẩu tối thiểu 6 ký tự.")

    if fetch_one("SELECT id FROM customers WHERE phone = %s", (clean_phone,)):
        raise CustomerError(f"Số điện thoại '{clean_phone}' đã được đăng ký.")
    if fetch_one("SELECT id FROM customers WHERE LOWER(email) = LOWER(%s)", (clean_email,)):
        raise CustomerError(f"Email '{clean_email}' đã được sử dụng.")

    pw_hash = generate_password_hash(password)
    row = execute_sql(
        """
        INSERT INTO customers (full_name, phone, email, password_hash)
        VALUES (%s, %s, %s, %s)
        RETURNING id, full_name, phone, email, is_active, created_at
        """,
        (clean_name, clean_phone, clean_email, pw_hash),
    )
    customer = _public_customer(row)
    assert customer is not None
    claim_guest_orders_for_customer(customer["id"], clean_phone, clean_email)
    return customer


def claim_guest_orders_for_customer(customer_id: int, phone: str, email: str = "") -> int:
    """Gắn các đơn hàng khách vãng lai có cùng SĐT hoặc Email vào tài khoản khách hàng."""
    if has_app_context() and not current_app.extensions.get("db_pool"):
        return 0
    clean_phone = (phone or "").strip()
    clean_email = (email or "").strip().lower()
    if not customer_id or (not clean_phone and not clean_email):
        return 0
    res = execute_sql(
        """
        UPDATE orders
        SET customer_id = %s, updated_at = NOW()
        WHERE customer_id IS NULL
          AND (
              phone = %s
              OR (%s <> '' AND LOWER(email) = LOWER(%s))
          )
        """,
        (customer_id, clean_phone, clean_email, clean_email),
    )
    return int(res) if isinstance(res, int) else 0


def authenticate_customer(identifier: str, password: str) -> dict[str, Any]:
    """Xác thực khách hàng bằng Số điện thoại hoặc Email."""
    clean_id = (identifier or "").strip()
    if not clean_id or not password:
        raise CustomerError("Vui lòng nhập SĐT/Email và mật khẩu.")

    row = fetch_one(
        "SELECT * FROM customers WHERE phone = %s OR LOWER(email) = LOWER(%s)",
        (clean_id, clean_id),
    )
    if not row or not check_password_hash(row["password_hash"], password):
        raise CustomerError("Thông tin đăng nhập hoặc mật khẩu chưa chính xác.")
    if not row.get("is_active", True):
        raise CustomerError("Tài khoản khách hàng này hiện đang bị tạm khóa. Vui lòng liên hệ 1900 6868.")

    customer = _public_customer(row)
    assert customer is not None
    return customer


def get_customer_by_id(customer_id: int) -> dict[str, Any] | None:
    """Lấy thông tin công khai của tài khoản khách hàng."""
    row = fetch_one(
        "SELECT id, full_name, phone, email, is_active, created_at FROM customers WHERE id = %s",
        (customer_id,),
    )
    return _public_customer(row)


def list_customer_orders(customer_id: int) -> list[dict[str, Any]]:
    """Lấy lịch sử đơn hàng thuộc về khách hàng (gồm cả đơn đặt trước đó bằng cùng SĐT/Email)."""
    return fetch_all(
        """
        SELECT o.*,
               COALESCE((SELECT SUM(oi.quantity) FROM order_items oi WHERE oi.order_id = o.id), 0) AS item_count,
               COALESCE((SELECT MIN(oi.product_name_snapshot) FROM order_items oi WHERE oi.order_id = o.id), '') AS first_item
        FROM orders o
        JOIN customers c ON c.id = %s
        WHERE o.customer_id = c.id
           OR (
               o.customer_id IS NULL
               AND (
                   o.phone = c.phone
                   OR (COALESCE(c.email, '') <> '' AND LOWER(o.email) = LOWER(c.email))
               )
           )
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT 50
        """,
        (customer_id,),
    )


def list_customer_addresses(customer_id: int) -> list[dict[str, Any]]:
    """Lấy sổ địa chỉ giao hàng hành chính đã lưu của khách."""
    return fetch_all(
        """
        SELECT *
        FROM customer_addresses
        WHERE customer_id = %s
        ORDER BY is_default DESC, id ASC
        """,
        (customer_id,),
    )


def add_customer_address(
    customer_id: int,
    *,
    recipient_name: str,
    phone: str,
    province_name: str,
    ward_name: str,
    street_address: str,
    is_default: bool = False,
) -> dict[str, Any]:
    """Thêm địa chỉ giao hàng mới vào sổ địa chỉ khách hàng."""
    prov = (province_name or "").strip()
    ward = (ward_name or "").strip()
    street = (street_address or "").strip()
    rname = (recipient_name or "").strip()
    rphone = (phone or "").strip()
    if not rname or not rphone or not prov or not ward or len(street) < 3:
        raise CustomerError("Vui lòng chọn đầy đủ Tỉnh/TP, Phường/Xã và nhập địa chỉ cụ thể.")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM customer_addresses WHERE customer_id = %s",
                (customer_id,),
            )
            cnt_row = cur.fetchone()
            has_existing = int(cnt_row["cnt"]) > 0 if cnt_row else False
            effective_default = bool(is_default or not has_existing)
            if effective_default:
                cur.execute(
                    "UPDATE customer_addresses SET is_default = FALSE WHERE customer_id = %s",
                    (customer_id,),
                )
            cur.execute(
                """
                INSERT INTO customer_addresses (
                    customer_id, recipient_name, phone, province_name, ward_name, street_address, is_default
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (customer_id, rname, rphone, prov, ward, street, effective_default),
            )
            row = cur.fetchone()
            return dict(row)


def set_default_customer_address(customer_id: int, address_id: int) -> None:
    """Đặt địa chỉ mặc định trong sổ địa chỉ khách hàng."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM customer_addresses WHERE id = %s AND customer_id = %s",
                (address_id, customer_id),
            )
            if cur.fetchone() is None:
                raise CustomerError("Không tìm thấy địa chỉ thuộc tài khoản của bạn.")
            cur.execute(
                "UPDATE customer_addresses SET is_default = FALSE WHERE customer_id = %s",
                (customer_id,),
            )
            cur.execute(
                "UPDATE customer_addresses SET is_default = TRUE WHERE id = %s AND customer_id = %s",
                (address_id, customer_id),
            )


def delete_customer_address(customer_id: int, address_id: int) -> None:
    """Xóa địa chỉ khỏi sổ địa chỉ và tự nâng địa chỉ cũ nhất lên mặc định nếu cần."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, is_default FROM customer_addresses WHERE id = %s AND customer_id = %s",
                (address_id, customer_id),
            )
            row = cur.fetchone()
            if row is None:
                raise CustomerError("Không tìm thấy địa chỉ thuộc tài khoản của bạn.")
            cur.execute(
                "DELETE FROM customer_addresses WHERE id = %s AND customer_id = %s",
                (address_id, customer_id),
            )
            if row["is_default"]:
                cur.execute(
                    "SELECT id FROM customer_addresses WHERE customer_id = %s ORDER BY id ASC LIMIT 1",
                    (customer_id,),
                )
                nxt = cur.fetchone()
                if nxt:
                    cur.execute(
                        "UPDATE customer_addresses SET is_default = TRUE WHERE id = %s",
                        (nxt["id"],),
                    )


def admin_list_customers(q: str = "", page: int = 1, per_page: int = 15) -> dict[str, Any]:
    """Liệt kê danh sách khách hàng kèm thống kê số đơn và tổng chi tiêu cho Admin CRM."""
    clean_q = (q or "").strip()
    clauses: list[str] = []
    params: list[Any] = []
    if clean_q:
        like_q = f"%{clean_q}%"
        clauses.append("(c.full_name ILIKE %s OR c.phone ILIKE %s OR c.email ILIKE %s)")
        params.extend([like_q, like_q, like_q])
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    agg = fetch_one(f"SELECT COUNT(*) AS cnt FROM customers c {where_sql}", tuple(params))
    total = int(agg["cnt"]) if agg else 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    safe_page = max(1, min(page, total_pages))
    offset = (safe_page - 1) * per_page

    items = fetch_all(
        f"""
        SELECT c.id, c.full_name, c.phone, c.email, c.is_active, c.created_at,
               COUNT(o.id) AS order_count,
               COALESCE(SUM(CASE WHEN o.status <> 'Đã huỷ' THEN o.total_amount ELSE 0 END), 0) AS total_spent,
               MAX(o.created_at) AS last_order_at
        FROM customers c
        LEFT JOIN orders o ON o.customer_id = c.id
        {where_sql}
        GROUP BY c.id
        ORDER BY c.created_at DESC, c.id DESC
        LIMIT %s OFFSET %s
        """,
        tuple(params + [per_page, offset]),
    )
    return {
        "items": items,
        "total": total,
        "page": safe_page,
        "total_pages": total_pages,
        "has_prev": safe_page > 1,
        "has_next": safe_page < total_pages,
    }


def toggle_customer_active(customer_id: int) -> dict[str, Any]:
    """Khóa hoặc mở khóa tài khoản khách hàng từ màn hình Admin."""
    row = execute_sql(
        """
        UPDATE customers
        SET is_active = NOT is_active, updated_at = NOW()
        WHERE id = %s
        RETURNING id, full_name, phone, email, is_active, created_at
        """,
        (customer_id,),
    )
    if not row:
        raise CustomerError(f"Không tìm thấy khách hàng #{customer_id}.")
    res = _public_customer(row)
    assert res is not None
    return res
