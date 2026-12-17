"""W05：作答資料與辨識品質檢查（R05 第一關）。

先查資料是否足夠、辨識是否可信，才做數學判斷。
"""
from __future__ import annotations

from dataclasses import dataclass, field

QUALITY_VERSION = "0.1.0"
MIN_CONFIDENCE = 0.6  # 先導設定；W14 依先導資料重估
# 嚴重歧義：這些地方辨識錯一個符號，數學意義就不同
SEVERE_FLAGS = {"minus_sign", "exponent", "fraction_scope", "line_split"}

NO_CONTENT = {"blank": "BLANK", "skipped": "SKIPPED", "missing": "MISSING_DATA", "unsubmitted": "UNSUBMITTED"}


@dataclass(frozen=True)
class QualityResult:
    action: str                      # PROCEED：可以往下判斷；REPROCESS：請辨識端重處理；INSUFFICIENT：資料不足
    reason_codes: tuple = field(default_factory=tuple)
    raw_lines: tuple = field(default_factory=tuple)


def check_quality(attempt: dict) -> QualityResult:
    status = attempt["submission_status"]
    if status in NO_CONTENT:
        # 空白、跳過、缺資料、未提交都不新增證據；缺資料不能當成空白
        return QualityResult("INSUFFICIENT", (NO_CONTENT[status],))
    lines = tuple(attempt.get("raw_lines") or ())
    if not lines:
        return QualityResult("INSUFFICIENT", ("NO_LINES",))
    q = attempt.get("quality") or {}
    if q.get("status") == "failed":
        return QualityResult("INSUFFICIENT", ("RECOGNITION_FAILED",), lines)
    flags = set(q.get("flags") or ())
    severe = sorted(flags & SEVERE_FLAGS)
    low = q.get("confidence", 1.0) < MIN_CONFIDENCE
    if q.get("status") == "ambiguous" or severe or low:
        codes = tuple(f"AMBIGUOUS_{f.upper()}" for f in severe) + (("LOW_CONFIDENCE",) if low else ())
        codes = codes or ("AMBIGUOUS",)
        # 第一次先請辨識端重處理；已重處理仍有歧義就回退，不因為某條規則剛好符合就當作沒歧義
        if "reprocessed" in flags:
            return QualityResult("INSUFFICIENT", codes + ("STILL_AMBIGUOUS_AFTER_REPROCESS",), lines)
        return QualityResult("REPROCESS", codes, lines)
    return QualityResult("PROCEED", (), lines)
