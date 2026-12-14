"""Chấm điểm 5 áp lực cạnh tranh (owner, 14/12/2026; CGBA buổi 1, Long Phan, tệp 1.1.2 Five Forces Model): the owner scores each of Porter's
five forces on an ICB level-4 industry, +1 low pressure (good for margins), 0 middle, −1 high, each with a reason. The total only when all
five are scored; nothing is filled in. The owner's own opinion, kept in their store (`settings/five_forces_<ICB>`) and never sent anywhere."""

MAX_REASON = 400
# (key, force, what the lesson weighs in it)
FORCES = (
    ("rivalry", "Cạnh tranh giữa các đối thủ hiện hữu", "Mức tập trung ngành, khả năng khác biệt hóa sản phẩm, chi phí chuyển đổi của khách hàng"),
    ("new_entrants", "Đối thủ tiềm ẩn gia nhập ngành", "Rào cản gia nhập, lợi thế quy mô, vốn đầu tư cần có để vào ngành"),
    ("substitutes", "Sản phẩm thay thế", "Công nghệ hay giải pháp mới có thể thay nhu cầu của ngành"),
    ("buyers", "Quyền đàm phán của khách hàng", "Ít người mua mà mua lớn thì ép được giá; khách nhỏ lẻ thì không"),
    ("suppliers", "Quyền đàm phán của nhà cung cấp", "Mức độc quyền của nguyên liệu đầu vào; doanh nghiệp tự chủ đầu vào thì đỡ áp lực"),
)
KEYS = tuple(k for k, _, _ in FORCES)
EDGE = 2  # above +2 low pressure, below −2 fierce, between them middle (the lesson's scale)


class FiveForcesError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def validate(sheet: dict) -> dict[str, dict]:
    """Every force with its score (−1, 0, 1 or None when not scored) and reason; a scored force needs a reason."""
    if not isinstance(sheet, dict) or any(k not in KEYS for k in sheet):
        raise FiveForcesError("unknown_force", "Chỉ chấm 5 áp lực cạnh tranh.")
    out = {}
    for key, label, _ in FORCES:
        row = sheet.get(key) or {}
        score = row.get("score")
        if score is not None and (type(score) is not int or score not in (-1, 0, 1)):
            raise FiveForcesError("invalid_score", f"{label}: điểm là -1, 0 hoặc +1.")
        reason = " ".join(str(row.get("reason") or "").split())
        if len(reason) > MAX_REASON or (score is not None and not reason):
            raise FiveForcesError("missing_reason", f"{label}: ghi lý do cho điểm đã chấm, tối đa {MAX_REASON} ký tự.")
        out[key] = {"score": score, "reason": reason}
    return out


def summary(sheet: dict[str, dict]) -> dict:
    """The total and its band ("thap", "trung_binh", "khoc_liet"), or the forces not scored yet and no total."""
    missing = [k for k in KEYS if (sheet.get(k) or {}).get("score") is None]
    if missing:
        return {"total": None, "band": None, "missing": missing}
    total = sum(sheet[k]["score"] for k in KEYS)
    return {"total": total, "band": "thap" if total > EDGE else "khoc_liet" if total < -EDGE else "trung_binh", "missing": []}
