"""Nghiệp vụ tra cứu và kiểm tra hạn bảo hành theo Serial Number, Mã bảo hành hoặc SĐT."""

from datetime import date
from typing import Any

from shop_camera.db import fetch_all


def lookup_warranties(query: str) -> list[dict[str, Any]]:
    """Tra cứu phiếu bảo hành công khai dựa trên Serial, Mã phiếu hoặc SĐT khách hàng."""
    clean_q = (query or "").strip()
    if not clean_q:
        return []

    rows = fetch_all(
        """
        SELECT w.*, p.name AS product_name, p.condition, p.mount_type,
               o.order_code, b.name AS brand_name
        FROM warranties w
        JOIN products p ON p.id = w.product_id
        JOIN brands b ON b.id = p.brand_id
        JOIN orders o ON o.id = w.order_id
        WHERE w.serial_number ILIKE %s
           OR w.warranty_code ILIKE %s
           OR w.customer_phone = %s
        ORDER BY w.start_date DESC, w.id DESC
        """,
        (clean_q, clean_q, clean_q),
    )

    today = date.today()
    for row in rows:
        end_d = row["end_date"]
        remaining = (end_d - today).days if end_d else 0
        row["remaining_days"] = max(0, remaining)
        if row["status"] == "active" and remaining <= 0:
            row["effective_status"] = "expired"
        else:
            row["effective_status"] = row["status"]

    return rows
