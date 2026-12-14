"""Chọn model, công cụ thị giác và SOP theo nhãn WAI-ARIA đang hiển thị."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

from harness.runtime.models_catalog import cheapest_chat_model, compute_standardized_cost, list_models
from harness.runtime.types import ModelRoute, Snapshot, StepContext


ROOM_LABELS = {
    "tien_sanh": ("tien sanh", "kiem the", "ma thanh vien", "mat khau", "dang nhap", "xac thuc vao cua"),
    "muc_luc": ("muc luc", "gia trung bay", "ke an ban", "ke sach", "khoa dong", "banh so", "den ban", "to dan", "ngan the"),
    "khi_ap": ("khi ap", "bao goi", "bao quan", "quy che", "ho so vat pham", "ho so an ban", "ngan tu"),
    "thu_ngan": ("thu ngan", "khay vi", "dat coc", "nhan coc", "so giao dich", "thanh toan", "nguon vi", "hoan tra"),
}
SUBGOALS = {
    "tien_sanh": "Đăng nhập theo nhãn và thông tin ủy thác, dùng mật khẩu vault.",
    "muc_luc": "Đọc yêu cầu, soi kệ ảnh và xác thực mã tem bằng ổ khóa.",
    "khi_ap": "Đọc hồ sơ cùng quy chế hiện tại, chọn bao gói và ngăn tủ đúng vùng.",
    "thu_ngan": "Điền dữ kiện đã xác thực, đối soát giao dịch và bàn giao OTP.",
}


def _normal(text: str) -> str:
    folded = unicodedata.normalize("NFD", str(text).casefold().replace("đ", "d"))
    return " ".join("".join(c for c in folded if not unicodedata.combining(c)).split())


def _needs_visual(snapshot: Snapshot) -> bool:
    images = [r for r in snapshot.get("refs", []) if r.get("role") == "img"]
    if len(images) < 2:
        return False
    # Tên chỉ ghi vị trí không đủ phân biệt màu, biểu tượng và dấu niêm phong.
    for image in images:
        description = _normal(f"{image.get('name', '')} {image.get('described_by', '')}")
        color = bool(re.search(r"\b(do|xanh|vang|tim|nau|den|trang|cam|hong|color|red|blue|green)\b", description))
        symbol = any(s in description for s in ("bieu tuong", "hoa van", "hinh ", "symbol", "icon"))
        seal = any(s in description for s in ("niem phong", "dau sap", "seal"))
        if not (color and symbol and seal):
            return True
    return False


def _context_id(snapshot: Snapshot, visual: bool) -> str:
    refs = snapshot.get("refs") or []
    if any(r.get("autocomplete") == "one-time-code" for r in refs):
        return "thu_ngan"
    if visual:
        return "muc_luc"
    # Ưu tiên tên điều khiển/vùng hiện tại; văn bản có thể nhắc lại phòng cũ.
    labels = _normal("\n".join(f"{r.get('name', '')} {r.get('region', '')}" for r in refs))
    scores = {room: sum(cue in labels for cue in cues) for room, cues in ROOM_LABELS.items()}
    if not any(scores.values()):
        text = _normal(str(snapshot.get("text") or "") + "\n" + str(snapshot.get("ax_tree") or ""))
        scores = {room: sum(cue in text for cue in cues) for room, cues in ROOM_LABELS.items()}
    return max(scores, key=scores.get)


@lru_cache(maxsize=1)
def _chat_tiers() -> tuple[str, ...]:
    models = list_models(role_group="chat")
    return tuple(str(m["model_id"]) for m in sorted(
        models,
        key=lambda m: compute_standardized_cost(str(m["model_id"]), {"input_tokens": 1000, "output_tokens": 1000}),
    ))


def select_model(snapshot: Snapshot, ctx: StepContext) -> ModelRoute:
    """Không dùng thứ tự phòng; chỉ bật ảnh cho kệ thiếu mô tả, nâng model khi rủi ro tăng."""
    visual = _needs_visual(snapshot)
    context_id = _context_id(snapshot, visual)
    otp = any(r.get("autocomplete") == "one-time-code" for r in snapshot.get("refs", []))
    failures = int(ctx.get("consecutive_failures") or 0)
    upgrade = failures >= 2 or bool(ctx.get("weak_requested_upgrade"))
    sensitive = not otp and (context_id in ("muc_luc", "thu_ngan", "khi_ap") or bool(snapshot.get("alerts")))
    tier = 1 if sensitive else 0
    models = _chat_tiers()
    model = models[min(tier, len(models) - 1)] if models else cheapest_chat_model()
    if upgrade:
        model = "gemini-3.5-flash-lite"
    return {
        "model": model,
        "reasoning_effort": "medium" if sensitive or upgrade else "low",
        "max_output_tokens": None,
        "temperature": None,
        "send_image": visual,
        "use_visual_decision": visual,
        "context_id": context_id,
        "subgoal": SUBGOALS[context_id],
        "reason": f"nhãn WAI-ARIA: {context_id}; thị giác={visual}; model={model}; nâng cấp={upgrade}",
    }
