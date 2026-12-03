"""Nghiệp vụ giỏ hàng theo Session: luôn lấy giá live từ PostgreSQL và kiểm tra tương thích ngàm."""

from typing import Any

from flask import current_app

from shop_camera.db import fetch_all


def _calc_shipping_and_deposit(
    subtotal: int,
    delivery_method: str = "ship",
    payment_method: str = "cod",
) -> tuple[int, int]:
    """Tính phí vận chuyển bảo hiểm và số tiền cọc giữ máy theo chính sách cửa hàng."""
    if subtotal == 0 or delivery_method == "pickup":
        shipping_fee = 0
    elif subtotal >= current_app.config["FREE_SHIP_THRESHOLD"]:
        shipping_fee = 0
    else:
        shipping_fee = current_app.config["INSURED_SHIPPING_FEE"]

    grand = subtotal + shipping_fee
    deposit_amount = 0
    if grand > 0 and (
        payment_method == "deposit_store" or grand >= current_app.config["DEPOSIT_THRESHOLD"]
    ):
        deposit_amount = int(round(grand * current_app.config["DEPOSIT_RATE"]))

    return shipping_fee, deposit_amount


def check_mount_compatibility(items: list[dict[str, Any]]) -> list[str]:
    """
    Kiểm tra sự tương thích ngàm ống kính giữa Body và Lens đang nằm trong giỏ hàng.
    Trả về danh sách cảnh báo nếu có cặp Body và Lens khác ngàm.
    """
    body_mounts = {
        it["product"]["mount_type"]
        for it in items
        if it["product"]["product_type"] in ("body", "combo")
        and it["product"]["mount_type"] not in ("", "Universal")
    }
    lens_mounts = {
        it["product"]["mount_type"]
        for it in items
        if it["product"]["product_type"] == "lens"
        and it["product"]["mount_type"] not in ("", "Universal")
    }

    warnings: list[str] = []
    if body_mounts and lens_mounts:
        mismatched = lens_mounts - body_mounts
        if mismatched:
            warnings.append(
                f"Cảnh báo ngàm: Giỏ hàng đang có thân máy ngàm {', '.join(sorted(body_mounts))} "
                f"nhưng ống kính lại thuộc ngàm {', '.join(sorted(mismatched))}. "
                "Vui lòng kiểm tra kỹ hoặc trang bị thêm ngàm chuyển (Adapter)!"
            )
    return warnings


def get_cart_details(
    raw_cart: dict[str, int],
    delivery_method: str = "ship",
    payment_method: str = "cod",
) -> dict[str, Any]:
    """
    Truy vấn giá & tồn kho thực tế từ PostgreSQL cho giỏ hàng trong Session.
    Trả về giỏ đã chuẩn hóa (khớp tồn kho), tổng tiền và cảnh báo tương thích ngàm.
    """
    parsed: dict[int, int] = {}
    for k, v in (raw_cart or {}).items():
        try:
            pid = int(k)
            qty = int(v)
            if pid > 0 and qty > 0:
                parsed[pid] = qty
        except (TypeError, ValueError):
            continue

    if not parsed:
        return {
            "items": [],
            "updated_session_cart": {},
            "subtotal": 0,
            "shipping_fee": 0,
            "deposit_amount": 0,
            "grand_total": 0,
            "total_qty": 0,
            "mount_warnings": [],
        }

    rows = fetch_all(
        """
        SELECT p.*, b.name AS brand_name, c.name AS category_name
        FROM products p
        JOIN brands b ON b.id = p.brand_id
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = ANY(%s) AND p.is_active = TRUE
        """,
        (list(parsed.keys()),),
    )
    row_map = {r["id"]: r for r in rows}

    items: list[dict[str, Any]] = []
    updated_session_cart: dict[str, int] = {}
    subtotal = 0
    total_qty = 0

    for pid, req_qty in parsed.items():
        product = row_map.get(pid)
        if not product or product["stock"] <= 0:
            continue

        actual_qty = min(req_qty, int(product["stock"]))
        if actual_qty <= 0:
            continue

        unit_price = int(product["price"])
        line_total = unit_price * actual_qty
        subtotal += line_total
        total_qty += actual_qty
        updated_session_cart[str(pid)] = actual_qty

        items.append(
            {
                "product": product,
                "quantity": actual_qty,
                "unit_price": unit_price,
                "line_total": line_total,
                "is_max": actual_qty >= int(product["stock"]),
                "adjusted": actual_qty < req_qty,
            }
        )

    shipping_fee, deposit_amount = _calc_shipping_and_deposit(
        subtotal, delivery_method=delivery_method, payment_method=payment_method
    )
    grand_total = subtotal + shipping_fee
    mount_warnings = check_mount_compatibility(items)

    return {
        "items": items,
        "updated_session_cart": updated_session_cart,
        "subtotal": subtotal,
        "shipping_fee": shipping_fee,
        "deposit_amount": deposit_amount,
        "grand_total": grand_total,
        "total_qty": total_qty,
        "mount_warnings": mount_warnings,
    }
