"""Nghiệp vụ tra cứu, đặt lịch sửa chữa / vệ sinh (RMA) và quản lý bảo hành điện tử."""

import uuid
from datetime import date, datetime
from typing import Any

from shop_camera.db import execute_sql, fetch_all, fetch_one


class ServiceTicketError(ValueError):
    """Lỗi nghiệp vụ khi tạo hoặc cập nhật phiếu bảo hành / sửa chữa."""


TICKET_STATUS_LABELS: dict[str, str] = {
    "pending": "Chờ tiếp nhận",
    "inspecting": "Đang kiểm tra kỹ thuật",
    "repairing": "Đang vệ sinh / sửa chữa",
    "ready_for_pickup": "Sẵn sàng trả máy",
    "completed": "Đã hoàn tất",
    "rejected": "Từ chối / Khách hủy",
}

SERVICE_TYPE_LABELS: dict[str, str] = {
    "cleaning_calibration": "Vệ sinh cảm biến & cân nét",
    "warranty_swap": "Bao test / Bảo hành 1 đổi 1",
    "manufacturer_warranty": "Bảo hành chính hãng định kỳ",
    "paid_repair": "Sửa chữa dịch vụ / Thay linh kiện",
}


def lookup_warranties(query: str) -> list[dict[str, Any]]:
    """Tra cứu phiếu bảo hành công khai dựa trên Serial, Mã phiếu hoặc SĐT khách hàng."""
    clean_q = (query or "").strip()
    if not clean_q:
        return []

    rows = fetch_all(
        """
        SELECT w.*, p.name AS product_name, p.condition, p.mount_type,
               p.origin_type, p.test_days, o.order_code, b.name AS brand_name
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


def lookup_service_tickets(query: str) -> list[dict[str, Any]]:
    """Tra cứu tiến độ phiếu sửa chữa / vệ sinh máy ảnh theo mã RMA, Serial hoặc SĐT."""
    clean_q = (query or "").strip()
    if not clean_q:
        return []

    rows = fetch_all(
        """
        SELECT *
        FROM warranty_service_tickets
        WHERE ticket_code ILIKE %s
           OR serial_number ILIKE %s
           OR customer_phone = %s
        ORDER BY created_at DESC, id DESC
        """,
        (clean_q, clean_q, clean_q),
    )
    for r in rows:
        r["status_label"] = TICKET_STATUS_LABELS.get(r["status"], r["status"])
    return rows


def create_service_ticket(
    *,
    customer_name: str,
    customer_phone: str,
    device_name: str,
    serial_number: str = "",
    service_type: str = "cleaning_calibration",
    shutter_count: int | None = None,
    received_accessories: str = "",
    issue_description: str,
) -> dict[str, Any]:
    """Tạo phiếu tiếp nhận bảo hành / vệ sinh cảm biến / sửa chữa RMA mới."""
    allowed_types = ("warranty_swap", "manufacturer_warranty", "cleaning_calibration", "paid_repair")
    if service_type not in allowed_types:
        raise ServiceTicketError("Loại dịch vụ không hợp lệ.")
    if not customer_name.strip() or not customer_phone.strip() or not device_name.strip() or not issue_description.strip():
        raise ServiceTicketError("Vui lòng điền đầy đủ thông tin bắt buộc.")

    ticket_code = f"RMA-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"
    row = execute_sql(
        """
        INSERT INTO warranty_service_tickets (
            ticket_code, serial_number, customer_name, customer_phone,
            device_name, service_type, shutter_count, received_accessories,
            issue_description, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
        RETURNING *
        """,
        (
            ticket_code,
            serial_number.strip().upper(),
            customer_name.strip(),
            customer_phone.strip(),
            device_name.strip(),
            service_type,
            shutter_count,
            received_accessories.strip(),
            issue_description.strip(),
        ),
    )
    return dict(row)


def list_service_tickets(status_tab: str = "all", q: str = "") -> dict[str, Any]:
    """Liệt kê phiếu sửa chữa/vệ sinh kèm thống kê số lượng theo trạng thái cho Admin."""
    counts_rows = fetch_all("SELECT status, COUNT(*) AS cnt FROM warranty_service_tickets GROUP BY status")
    status_counts = {r["status"]: int(r["cnt"]) for r in counts_rows}

    clauses: list[str] = []
    params: list[Any] = []
    if status_tab != "all":
        clauses.append("status = %s")
        params.append(status_tab)
    if q.strip():
        like_q = f"%{q.strip()}%"
        clauses.append("(ticket_code ILIKE %s OR serial_number ILIKE %s OR customer_phone ILIKE %s OR customer_name ILIKE %s)")
        params.extend([like_q, like_q, like_q, like_q])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    items = fetch_all(
        f"SELECT * FROM warranty_service_tickets {where_sql} ORDER BY created_at DESC, id DESC",
        tuple(params),
    )
    for r in items:
        r["status_label"] = TICKET_STATUS_LABELS.get(r["status"], r["status"])

    return {
        "items": items,
        "status_counts": status_counts,
        "total_all": sum(status_counts.values()),
    }


def update_service_ticket(
    ticket_id: int,
    *,
    status: str,
    estimated_cost: int = 0,
    shutter_count: int | None = None,
    received_accessories: str = "",
    admin_note: str = "",
) -> dict[str, Any]:
    """Cập nhật tiến độ, chi phí dự kiến và ghi chú kỹ thuật viên cho phiếu RMA."""
    if status not in TICKET_STATUS_LABELS:
        raise ServiceTicketError("Trạng thái phiếu RMA không hợp lệ.")
    existing = fetch_one("SELECT id FROM warranty_service_tickets WHERE id = %s", (ticket_id,))
    if not existing:
        raise ServiceTicketError(f"Không tìm thấy phiếu RMA #{ticket_id}.")

    updated = execute_sql(
        """
        UPDATE warranty_service_tickets
        SET status = %s,
            estimated_cost = %s,
            shutter_count = %s,
            received_accessories = %s,
            admin_note = %s,
            updated_at = NOW()
        WHERE id = %s
        RETURNING *
        """,
        (
            status,
            max(0, int(estimated_cost or 0)),
            shutter_count,
            received_accessories.strip(),
            admin_note.strip(),
            ticket_id,
        ),
    )
    return dict(updated)
