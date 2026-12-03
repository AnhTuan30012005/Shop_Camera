"""Nghiệp vụ danh mục, sản phẩm, bộ lọc thông số, tương thích ngàm và so sánh máy ảnh."""

import json
import re
import unicodedata
from typing import Any

from shop_camera.db import fetch_all, fetch_one


def slugify_vn(text: str) -> str:
    """Chuyển chuỗi tiếng Việt có dấu thành slug ASCII an toàn cho URL."""
    text = text.replace("đ", "d").replace("Đ", "D")
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug or "san-pham"


def list_brands() -> list[dict[str, Any]]:
    """Lấy danh sách hãng kèm số lượng sản phẩm đang bán."""
    return fetch_all(
        """
        SELECT b.id, b.name, b.slug, b.country, b.description,
               COUNT(p.id) AS product_count
        FROM brands b
        LEFT JOIN products p ON p.brand_id = b.id AND p.is_active = TRUE
        GROUP BY b.id
        ORDER BY b.name ASC
        """
    )


def list_categories() -> list[dict[str, Any]]:
    """Lấy danh sách danh mục kèm số lượng sản phẩm đang bán."""
    return fetch_all(
        """
        SELECT c.id, c.name, c.slug, c.description,
               COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id AND p.is_active = TRUE
        GROUP BY c.id
        ORDER BY c.id ASC
        """
    )


def list_mount_types() -> list[str]:
    """Lấy danh sách các chuẩn ngàm hiện có trong hệ thống."""
    rows = fetch_all(
        """
        SELECT DISTINCT mount_type
        FROM products
        WHERE is_active = TRUE AND mount_type <> ''
        ORDER BY mount_type ASC
        """
    )
    return [r["mount_type"] for r in rows]


def search_products(
    *,
    q: str = "",
    category_slug: str = "",
    brand_slug: str = "",
    mount_type: str = "",
    condition: str = "",
    min_price: int | None = None,
    max_price: int | None = None,
    sort: str = "newest",
    page: int = 1,
    per_page: int = 12,
    active_only: bool = True,
    stock_filter: str = "all",
) -> dict[str, Any]:
    """Truy vấn danh sách sản phẩm phân trang và lọc đa điều kiện."""
    clauses: list[str] = []
    params: list[Any] = []

    if active_only:
        clauses.append("p.is_active = TRUE")

    if q:
        clauses.append("(p.name ILIKE %s OR p.sku ILIKE %s OR b.name ILIKE %s)")
        like_q = f"%{q}%"
        params.extend([like_q, like_q, like_q])

    if category_slug:
        clauses.append("c.slug = %s")
        params.append(category_slug)

    if brand_slug:
        clauses.append("b.slug = %s")
        params.append(brand_slug)

    if mount_type:
        clauses.append("p.mount_type = %s")
        params.append(mount_type)

    if condition in ("new", "used"):
        clauses.append("p.condition = %s")
        params.append(condition)

    if min_price is not None:
        clauses.append("p.price >= %s")
        params.append(min_price)

    if max_price is not None:
        clauses.append("p.price <= %s")
        params.append(max_price)

    if stock_filter == "in_stock":
        clauses.append("p.stock > 2")
    elif stock_filter == "low_stock":
        clauses.append("p.stock BETWEEN 1 AND 2")
    elif stock_filter == "out_of_stock":
        clauses.append("p.stock = 0")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    sort_map = {
        "newest": "p.created_at DESC, p.id DESC",
        "price_asc": "p.price ASC, p.id DESC",
        "price_desc": "p.price DESC, p.id DESC",
        "name_asc": "p.name ASC",
    }
    order_sql = sort_map.get(sort, sort_map["newest"])

    count_row = fetch_one(
        f"""
        SELECT COUNT(*) AS total
        FROM products p
        JOIN brands b ON b.id = p.brand_id
        JOIN categories c ON c.id = p.category_id
        {where_sql}
        """,
        tuple(params),
    )
    total = int(count_row["total"]) if count_row else 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    safe_page = max(1, min(page, total_pages))
    offset = (safe_page - 1) * per_page

    items = fetch_all(
        f"""
        SELECT p.*, b.name AS brand_name, b.slug AS brand_slug,
               c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN brands b ON b.id = p.brand_id
        JOIN categories c ON c.id = p.category_id
        {where_sql}
        ORDER BY {order_sql}
        LIMIT %s OFFSET %s
        """,
        tuple(params + [per_page, offset]),
    )

    for item in items:
        if isinstance(item.get("specs"), str):
            item["specs"] = json.loads(item["specs"] or "{}")

    return {
        "items": items,
        "total": total,
        "page": safe_page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_prev": safe_page > 1,
        "has_next": safe_page < total_pages,
    }


def get_product_detail(product_id: int) -> dict[str, Any] | None:
    """Lấy đầy đủ thông tin sản phẩm, danh sách serial sẵn có và sản phẩm tương thích ngàm."""
    product = fetch_one(
        """
        SELECT p.*, b.name AS brand_name, b.slug AS brand_slug,
               c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN brands b ON b.id = p.brand_id
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = %s
        """,
        (product_id,),
    )
    if not product:
        return None

    if isinstance(product.get("specs"), str):
        product["specs"] = json.loads(product["specs"] or "{}")

    units = fetch_all(
        """
        SELECT id, serial_number, shutter_count, cosmetic_note, status, created_at
        FROM product_units
        WHERE product_id = %s AND status = 'available'
        ORDER BY id ASC
        """,
        (product_id,),
    )

    images = fetch_all(
        """
        SELECT id, filename, is_primary, sort_order
        FROM product_images
        WHERE product_id = %s
        ORDER BY is_primary DESC, sort_order ASC, id ASC
        """,
        (product_id,),
    )

    compatible = get_compatible_products(product)

    return {
        "product": product,
        "units": units,
        "images": images,
        "compatible": compatible,
    }


def get_compatible_products(product: dict[str, Any], limit: int = 4) -> list[dict[str, Any]]:
    """
    Tìm sản phẩm tương thích dựa trên loại và ngàm ống kính (mount_type):
    - Nếu đang xem Body hoặc Combo -> Gợi ý Lens cùng mount_type
    - Nếu đang xem Lens -> Gợi ý Body/Combo cùng mount_type
    - Kèm phụ kiện Universal
    """
    p_type = product.get("product_type")
    mount = product.get("mount_type", "")
    pid = product["id"]

    if p_type in ("body", "combo") and mount and mount != "Universal":
        return fetch_all(
            """
            SELECT p.id, p.name, p.price, p.condition, p.mount_type, p.stock, p.image_filename,
                   p.product_type, b.name AS brand_name
            FROM products p
            JOIN brands b ON b.id = p.brand_id
            WHERE p.is_active = TRUE AND p.id <> %s
              AND ((p.product_type = 'lens' AND p.mount_type = %s) OR p.mount_type = 'Universal')
            ORDER BY (p.product_type = 'lens') DESC, p.stock DESC
            LIMIT %s
            """,
            (pid, mount, limit),
        )

    if p_type == "lens" and mount and mount != "Universal":
        return fetch_all(
            """
            SELECT p.id, p.name, p.price, p.condition, p.mount_type, p.stock, p.image_filename,
                   p.product_type, b.name AS brand_name
            FROM products p
            JOIN brands b ON b.id = p.brand_id
            WHERE p.is_active = TRUE AND p.id <> %s
              AND p.product_type IN ('body', 'combo') AND p.mount_type = %s
            ORDER BY p.stock DESC
            LIMIT %s
            """,
            (pid, mount, limit),
        )

    return []


def get_compare_products(product_ids: list[int]) -> dict[str, Any]:
    """Lấy tối đa 3 sản phẩm để so sánh thông số kỹ thuật song song."""
    clean_ids: list[int] = []
    for pid in product_ids:
        if isinstance(pid, int) and pid > 0 and pid not in clean_ids:
            clean_ids.append(pid)
        if len(clean_ids) >= 3:
            break

    if not clean_ids:
        return {"products": [], "spec_keys": []}

    rows = fetch_all(
        """
        SELECT p.*, b.name AS brand_name, c.name AS category_name
        FROM products p
        JOIN brands b ON b.id = p.brand_id
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = ANY(%s)
        """,
        (clean_ids,),
    )
    row_map = {r["id"]: r for r in rows}
    ordered = [row_map[i] for i in clean_ids if i in row_map]

    spec_keys: list[str] = []
    for item in ordered:
        if isinstance(item.get("specs"), str):
            item["specs"] = json.loads(item["specs"] or "{}")
        for k in (item.get("specs") or {}).keys():
            if k not in spec_keys:
                spec_keys.append(k)

    return {"products": ordered, "spec_keys": spec_keys}
