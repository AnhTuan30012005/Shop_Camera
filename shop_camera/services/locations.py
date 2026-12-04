"""Dịch vụ tra cứu địa giới hành chính Việt Nam 2 cấp (provinces.open-api.vn/api/v2) kèm cache & fallback."""

import json
import threading
import time
import urllib.request
from typing import Any

PROVINCES_API_BASE = "https://provinces.open-api.vn/api/v2"
_CACHE_TTL_SECONDS = 6 * 3600
_LOCK = threading.Lock()
_PROVINCE_CACHE: tuple[float, list[dict[str, Any]]] | None = None
_WARD_CACHE: dict[int, tuple[float, list[dict[str, Any]]]] = {}

_FALLBACK_PROVINCES: list[dict[str, Any]] = [
    {"code": 1, "name": "Thành phố Hà Nội"},
    {"code": 4, "name": "Tỉnh Cao Bằng"},
    {"code": 8, "name": "Tỉnh Tuyên Quang"},
    {"code": 11, "name": "Tỉnh Điện Biên"},
    {"code": 12, "name": "Tỉnh Lai Châu"},
    {"code": 14, "name": "Tỉnh Sơn La"},
    {"code": 15, "name": "Tỉnh Lào Cai"},
    {"code": 19, "name": "Tỉnh Thái Nguyên"},
    {"code": 20, "name": "Tỉnh Lạng Sơn"},
    {"code": 22, "name": "Tỉnh Quảng Ninh"},
    {"code": 24, "name": "Tỉnh Bắc Ninh"},
    {"code": 25, "name": "Tỉnh Phú Thọ"},
    {"code": 31, "name": "Thành phố Hải Phòng"},
    {"code": 33, "name": "Tỉnh Hưng Yên"},
    {"code": 37, "name": "Tỉnh Ninh Bình"},
    {"code": 38, "name": "Tỉnh Thanh Hóa"},
    {"code": 40, "name": "Tỉnh Nghệ An"},
    {"code": 42, "name": "Tỉnh Hà Tĩnh"},
    {"code": 44, "name": "Tỉnh Quảng Trị"},
    {"code": 46, "name": "Thành phố Huế"},
    {"code": 48, "name": "Thành phố Đà Nẵng"},
    {"code": 51, "name": "Tỉnh Quảng Ngãi"},
    {"code": 52, "name": "Tỉnh Gia Lai"},
    {"code": 56, "name": "Tỉnh Khánh Hòa"},
    {"code": 66, "name": "Tỉnh Đắk Lắk"},
    {"code": 68, "name": "Tỉnh Lâm Đồng"},
    {"code": 75, "name": "Tỉnh Đồng Nai"},
    {"code": 79, "name": "Thành phố Hồ Chí Minh"},
    {"code": 80, "name": "Tỉnh Tây Ninh"},
    {"code": 82, "name": "Tỉnh Đồng Tháp"},
    {"code": 86, "name": "Tỉnh Vĩnh Long"},
    {"code": 91, "name": "Tỉnh An Giang"},
    {"code": 92, "name": "Thành phố Cần Thơ"},
    {"code": 96, "name": "Tỉnh Cà Mau"},
]

_FALLBACK_WARDS: dict[int, list[dict[str, Any]]] = {
    1: [
        {"code": 1001, "name": "Phường Hoàn Kiếm"},
        {"code": 1002, "name": "Phường Ba Đình"},
        {"code": 1003, "name": "Phường Đống Đa"},
        {"code": 1004, "name": "Phường Cầu Giấy"},
        {"code": 1005, "name": "Phường Hai Bà Trưng"},
    ],
    46: [
        {"code": 4601, "name": "Phường Thuận Hóa"},
        {"code": 4602, "name": "Phường Phú Xuân"},
        {"code": 4603, "name": "Phường An Cựu"},
        {"code": 4604, "name": "Phường Hương Thủy"},
        {"code": 4605, "name": "Phường Thủy Xuân"},
    ],
    48: [
        {"code": 4801, "name": "Phường Hải Châu"},
        {"code": 4802, "name": "Phường Thanh Khê"},
        {"code": 4803, "name": "Phường Sơn Trà"},
        {"code": 4804, "name": "Phường Ngũ Hành Sơn"},
        {"code": 4805, "name": "Phường Liên Chiểu"},
    ],
    79: [
        {"code": 7901, "name": "Phường Bến Nghé"},
        {"code": 7902, "name": "Phường Sài Gòn"},
        {"code": 7903, "name": "Phường Bến Thành"},
        {"code": 7904, "name": "Phường Cầu Ông Lãnh"},
        {"code": 7905, "name": "Phường Tân Định"},
        {"code": 7906, "name": "Phường Bình Thạnh"},
    ],
}


def _fetch_json(url: str, timeout: float = 6.0) -> Any:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ShopCamera/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_provinces() -> list[dict[str, Any]]:
    """Lấy danh sách Tỉnh/Thành phố (chuẩn hành chính 2 cấp, có cache & fallback)."""
    global _PROVINCE_CACHE
    now = time.monotonic()
    with _LOCK:
        if _PROVINCE_CACHE and (now - _PROVINCE_CACHE[0]) < _CACHE_TTL_SECONDS:
            return _PROVINCE_CACHE[1]

    try:
        raw = _fetch_json(f"{PROVINCES_API_BASE}/p/")
        if isinstance(raw, list) and raw:
            items = [
                {"code": int(p["code"]), "name": str(p["name"]).strip()}
                for p in raw
                if isinstance(p, dict) and p.get("code") and p.get("name")
            ]
            if items:
                with _LOCK:
                    _PROVINCE_CACHE = (now, items)
                return items
    except Exception:
        pass

    return list(_FALLBACK_PROVINCES)


def list_wards(province_code: int) -> list[dict[str, Any]]:
    """Lấy danh sách Phường/Xã theo mã Tỉnh/Thành phố."""
    now = time.monotonic()
    with _LOCK:
        cached = _WARD_CACHE.get(province_code)
        if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
            return cached[1]

    try:
        raw = _fetch_json(f"{PROVINCES_API_BASE}/p/{int(province_code)}?depth=2")
        wards_raw = raw.get("wards") if isinstance(raw, dict) else None
        if isinstance(wards_raw, list) and wards_raw:
            items = [
                {"code": int(w["code"]), "name": str(w["name"]).strip()}
                for w in wards_raw
                if isinstance(w, dict) and w.get("code") and w.get("name")
            ]
            if items:
                with _LOCK:
                    _WARD_CACHE[province_code] = (now, items)
                return items
    except Exception:
        pass

    if province_code in _FALLBACK_WARDS:
        return list(_FALLBACK_WARDS[province_code])

    # Fallback tổng quát nếu chọn tỉnh ngoài danh sách chi tiết khi offline
    return [
        {"code": province_code * 100 + 1, "name": "Phường Trung tâm"},
        {"code": province_code * 100 + 2, "name": "Xã / Phường lân cận"},
    ]
