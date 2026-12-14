"""Mô-đun [2] — Quan sát DOM & Cây WAI-ARIA thuần túy (`harness/agent/perception.py`, 0 phụ thuộc `memory`)."""
from __future__ import annotations

from typing import Any

from harness.runtime.agent_dom import aria_tree, collect_raw, wait_dom_settled
from harness.runtime.types import MAX_SNAPSHOT_CHARS, RefItem, Snapshot

# Ngưỡng opacity dưới mức này được xem là phần tử tàng hình (bẫy giao diện ẩn khỏi mắt người dùng)
INVISIBLE_OPACITY = 0.05

# Số vòng chờ tối đa khi trang vẫn còn `aria-busy="true"` hoặc fetch đang chờ sau một lần chờ khoảng lặng.
# Mỗi vòng `wait_dom_settled` tự chờ tối đa `SETTLE_TIMEOUT_MS`, nên tổng thời gian xấu nhất vẫn có trần.
MAX_SETTLE_ROUNDS = 4
SETTLE_QUIET_MS = 150
SETTLE_TIMEOUT_MS = 4000
BUSY_BACKOFF_MS = 120


def _is_busy(raw: dict[str, Any]) -> bool:
    """Trang còn đang cập nhật: có vùng `aria-busy="true"` hoặc còn fetch chưa trả về."""
    try:
        pending = int(raw.get("pending_fetch") or 0)
    except (TypeError, ValueError):
        pending = 0
    return bool(raw.get("busy")) or pending > 0


def _collect_settled(page: Any, snap_id: str) -> dict[str, Any]:
    """Chờ DOM ổn định rồi chụp; nếu bản chụp vẫn báo bận thì lùi một nhịp và chụp lại (có trần số vòng)."""
    raw: dict[str, Any] = {}
    last_error: Exception | None = None
    for _ in range(MAX_SETTLE_ROUNDS):
        wait_dom_settled(page, quiet_ms=SETTLE_QUIET_MS, timeout_ms=SETTLE_TIMEOUT_MS)
        try:
            raw = collect_raw(page, snap_id) or {}
        except Exception as e:  # noqa: BLE001 — trang đang điều hướng giữa chừng
            last_error = e
            page.wait_for_load_state("load")
            continue
        last_error = None
        if not _is_busy(raw):
            return raw
        page.wait_for_timeout(BUSY_BACKOFF_MS)
    if last_error is not None and not raw:
        # Lần cuối vẫn lỗi: thử chụp một lần nữa để lỗi thật (nếu có) hiện ra đúng chỗ.
        raw = collect_raw(page, snap_id) or {}
    return raw


def _is_invisible(it: dict[str, Any]) -> bool:
    try:
        return float(it.get("opacity", 1.0)) < INVISIBLE_OPACITY
    except (TypeError, ValueError):
        return False


def observe_page(page: Any, seq: int) -> Snapshot:
    """Thu thập `Snapshot` DOM/WAI-ARIA sạch từ trình duyệt (tách biệt hoàn toàn khỏi Working Memory).

    Kiểm nhanh riêng tệp này (Quick Unit Test):
      python -m pytest -q tests/public -k Perception   # $0, kiểm lọc opacity & cấu trúc Snapshot

    Tiêu chí kiểm chứng (Verification Criteria):
      - Hàm nhận đúng 2 tham số `(page, seq)` — tuyệt đối không nhận hay sửa `memory`.
      - Chờ DOM ổn định (`wait_dom_settled` + kiểm `raw["busy"]` / `raw["pending_fetch"]`) trước khi trả kết quả.
      - Loại bỏ 100% phần tử có `opacity < 0.05` khỏi `snapshot["refs"]`.
      - Đính đầy đủ `fingerprint` (`role|name|region`) và giới hạn `len(snapshot["text"]) <= MAX_SNAPSHOT_CHARS`.

    Lựa chọn kiến trúc của đội:
      - Chờ khoảng lặng 150 ms, mỗi vòng tối đa 4 s, tối đa 4 vòng nếu bản chụp vẫn báo bận: đủ cho cụm điều
        khiển dựng lại sau `aria-busy` (~250 ms) mà không làm chậm các bước thường (thường chỉ 1 vòng).
      - Phần tử tàng hình bị loại khỏi `refs` (Agent không thể nhắm tới), nhưng KHÔNG ghi chú vào `text`
        để không gợi ý mô hình đi tìm nút ẩn.
    """
    snap_id = f"s{seq}"
    raw = _collect_settled(page, snap_id)

    refs: list[RefItem] = []
    for it in raw.get("items") or []:
        if _is_invisible(it):
            continue
        role = str(it.get("role") or "")
        name = str(it.get("accessible_name") or "")
        region = str(it.get("region") or "")
        refs.append({
            "ref": it["ref"],
            "role": role,
            "name": name,
            "region": region,
            "in_dialog": bool(it.get("in_dialog")),
            "tag": str(it.get("tag") or ""),
            "input_type": str(it.get("input_type") or ""),
            "native_id": str(it.get("native_id") or ""),
            "autocomplete": str(it.get("autocomplete") or ""),
            "aria_invalid": bool(it.get("aria_invalid")),
            "described_by": str(it.get("described_by") or ""),
            "options": list(it.get("options") or []),
            "checked": it.get("checked"),
            "href": str(it.get("href") or ""),
            "src": str(it.get("src") or ""),
            "opacity": float(it.get("opacity", 1.0)),
            "bbox": dict(it.get("bbox") or {}),
            "fingerprint": str(it.get("fingerprint") or f"{role}|{name}|{region}"),
        })

    return {
        "snapshot_id": snap_id,
        "refs": refs,
        "text": str(raw.get("text") or "")[:MAX_SNAPSHOT_CHARS],
        "ax_tree": aria_tree(page),
        "alerts": list(raw.get("alerts") or []),
        "statuses": list(raw.get("statuses") or []),
        "url": str(raw.get("url") or ""),
    }
