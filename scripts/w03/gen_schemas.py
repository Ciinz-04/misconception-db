"""產生 schemas/*.schema.json（R03 最小資料契約 v0.1.0）。
修改契約時改這支程式再重新產生，不直接手改 JSON。"""
import json, sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "schemas")
VERSION = "0.1.0"
KU_VERSIONS = ["ku_v2"]  # 已取得的 KU 版本；新版本到位時加入

ID = {"type": "string", "minLength": 1, "pattern": r"^[A-Za-z0-9][A-Za-z0-9_.:#\-]*$"}
SEMVER = {"type": "string", "pattern": r"^\d+\.\d+\.\d+$"}
KU_ID = {"type": "string", "pattern": r"^[NASDFG]-\d-\d{1,2}-\d{1,2}$"}
KU_VER = {"enum": KU_VERSIONS}
# 本地暫定 ID（EQ-07b）或正式 ID（MC-ALG-003）
RULE_ID = {"type": "string", "pattern": r"^(MC-(NUM|ALG|FUN|COO|GEO|STA|PRB|TRN)-\d{3}|[A-Z]{2,3}-\d{2}[a-z]?)$"}
DATETIME_TZ = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$"}
SOURCE_REF = {"type": "string", "pattern": r"^(TH\d{2}|CAP\d{3}_\d{2}|SEED-[A-Za-z0-9_-]+|pending_source)$"}
CATEGORY = {"enum": ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]}
SUPPORT = {"enum": ["catalog_candidate", "reviewed_description", "executable", "validated"]}
EVIDENCE = {"enum": ["INSUFFICIENT", "UNRESOLVED", "CANDIDATE", "SUPPORTED", "NO_ERROR_OBSERVED"]}


def base(name, title, required, props, extra=None):
    s = {"$schema": "https://json-schema.org/draft/2020-12/schema",
         "$id": f"misconception-db/schemas/{name}/{VERSION}",
         "title": title, "x-contract-version": VERSION,
         "type": "object", "additionalProperties": False,
         "required": required, "properties": props}
    if extra: s.update(extra)
    return s


S = {}
S["misconception"] = base("misconception", "全域迷思（錯誤規則描述）",
    ["rule_id", "version", "description", "source_refs", "category", "trigger_spec", "counterexamples", "support_status"],
    {"rule_id": RULE_ID, "version": SEMVER,
     "description": {"type": "string", "minLength": 1, "description": "學生口吻的一句話錯誤想法"},
     "source_refs": {"type": "array", "minItems": 1, "items": SOURCE_REF, "uniqueItems": True},
     "category": CATEGORY,
     "secondary_category": {"anyOf": [CATEGORY, {"type": "null"}]},
     "trigger_spec": {"type": "object", "additionalProperties": False, "required": ["description"],
                      "properties": {"description": {"type": "string", "minLength": 1},
                                     "old_rule": {"type": ["string", "null"]}}},
     "counterexamples": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                         "required": ["input", "why_not_triggered"],
                         "properties": {"input": {"type": "string", "minLength": 1},
                                        "why_not_triggered": {"type": "string", "minLength": 1}}}},
     "support_status": SUPPORT,
     "ku_refs": {"type": "array", "items": KU_ID, "uniqueItems": True}},
    {"allOf": [
        # T2 必須寫舊規則
        {"if": {"properties": {"category": {"const": "T2"}}},
         "then": {"properties": {"trigger_spec": {"required": ["description", "old_rule"],
                                                  "properties": {"old_rule": {"type": "string", "minLength": 1}}}}}},
        # 可執行或已驗證的規則至少要有一個反例
        {"if": {"properties": {"support_status": {"enum": ["executable", "validated"]}}},
         "then": {"properties": {"counterexamples": {"minItems": 1}}}},
        # 只有 T1、T2、T6、T8 能成為可執行規則
        {"if": {"properties": {"support_status": {"enum": ["executable", "validated"]}}},
         "then": {"properties": {"category": {"enum": ["T1", "T2", "T6", "T8"]}}}}]})

S["mc_instance"] = base("mc_instance", "迷思在某個 KU 的實例",
    ["instance_id", "ku_id", "ku_version", "rule_id", "rule_version", "step_desc", "step_id", "validation_ref"],
    {"instance_id": {"type": "string", "pattern": r"^[NASDFG]-\d-\d{1,2}-\d{1,2}#(MC-[A-Z]{3}-\d{3}|[A-Z]{2,3}-\d{2}[a-z]?)$"},
     "ku_id": KU_ID, "ku_version": KU_VER, "rule_id": RULE_ID, "rule_version": SEMVER,
     "step_desc": {"type": "string", "minLength": 1, "description": "錯點步驟，例如「去括號」"},
     "step_id": {"anyOf": [ID, {"type": "null"}], "description": "思考鏈步驟 ID；步驟庫未完成時為 null"},
     "validation_ref": {"anyOf": [ID, {"type": "null"}], "description": "驗證報告 ID；尚未驗證時為 null"}})

S["item_template"] = base("item_template", "題目範本",
    ["template_id", "family_id", "ku_id", "ku_version", "parameters", "domain", "correct_solver", "rule_predictors", "validator", "difficulty_tag"],
    {"template_id": ID, "family_id": ID, "ku_id": KU_ID, "ku_version": KU_VER,
     "stem": {"type": "string", "minLength": 1},
     "parameters": {"type": "object", "minProperties": 1, "additionalProperties": {
         "type": "object", "additionalProperties": False, "required": ["type", "min", "max"],
         "properties": {"type": {"enum": ["int", "fraction"]}, "min": {"type": "number"}, "max": {"type": "number"},
                        "exclude": {"type": "array", "items": {"type": "number"}}}}},
     "domain": {"type": "array", "items": {"type": "string", "minLength": 1},
                "description": "參數之間的限制，例如 c != 0"},
     "correct_solver": ID,
     "rule_predictors": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                         "required": ["rule_id", "rule_version", "predictor"],
                         "properties": {"rule_id": RULE_ID, "rule_version": SEMVER, "predictor": ID}}},
     "validator": ID,
     "difficulty_tag": {"enum": ["easy", "medium", "hard"]}})

S["attempt"] = base("attempt", "一次作答事件",
    ["event_id", "learner_id", "question_id", "attempt_id", "batch_id", "timestamp", "submission_status",
     "raw_lines", "quality", "hint_seen", "answer_seen", "parent_attempt_id"],
    {"event_id": ID, "learner_id": ID, "question_id": ID, "attempt_id": ID, "batch_id": ID,
     "timestamp": DATETIME_TZ,
     "submission_status": {"enum": ["submitted", "blank", "skipped", "missing", "unsubmitted"]},
     "raw_lines": {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "null"}]},
     "quality": {"anyOf": [{"type": "null"}, {"type": "object", "additionalProperties": False,
                 "required": ["status", "confidence"],
                 "properties": {"status": {"enum": ["ok", "ambiguous", "failed"]},
                                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                                "flags": {"type": "array", "items": {"type": "string"}}}}]},
     "hint_seen": {"type": "boolean"}, "answer_seen": {"type": "boolean"},
     "parent_attempt_id": {"anyOf": [ID, {"type": "null"}]}},
    {"allOf": [
        # 有提交：至少一行算式，且要有品質欄位
        {"if": {"properties": {"submission_status": {"const": "submitted"}}},
         "then": {"properties": {"raw_lines": {"type": "array", "minItems": 1}, "quality": {"type": "object"}}}},
        # 空白：有交卷但沒寫，raw_lines 是空陣列
        {"if": {"properties": {"submission_status": {"const": "blank"}}},
         "then": {"properties": {"raw_lines": {"type": "array", "maxItems": 0}}}},
        # 跳過、缺資料、未提交：沒有作答內容，raw_lines 必須是 null（缺資料不能冒充空白）
        {"if": {"properties": {"submission_status": {"enum": ["skipped", "missing", "unsubmitted"]}}},
         "then": {"properties": {"raw_lines": {"type": "null"}}}}]})

S["diagnosis_event"] = base("diagnosis_event", "診斷事件",
    ["diagnosis_id", "source_event_id", "ku_id", "ku_version", "catalog_version", "parser_version",
     "evidence_status", "candidate_ids", "matches", "counterevidence", "reason_codes", "score", "probability"],
    {"diagnosis_id": ID, "source_event_id": ID,
     "ku_id": {"anyOf": [KU_ID, {"type": "null"}], "description": "KU 不明時為 null，不自創 ID"},
     "ku_version": {"anyOf": [KU_VER, {"type": "null"}]},
     "catalog_version": SEMVER, "parser_version": SEMVER,
     "evidence_status": EVIDENCE,
     "candidate_ids": {"type": "array", "items": RULE_ID, "uniqueItems": True},
     "matches": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                 "required": ["rule_id", "rule_version", "transition_index", "match_type"],
                 "properties": {"rule_id": RULE_ID, "rule_version": SEMVER,
                                "transition_index": {"type": "integer", "minimum": 0},
                                "match_type": {"enum": ["step", "final_only"]}}}},
     "counterevidence": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                         "required": ["rule_id", "source_event_id"],
                         "properties": {"rule_id": RULE_ID, "source_event_id": ID}}},
     "reason_codes": {"type": "array", "items": {"type": "string", "pattern": r"^[A-Z][A-Z0-9_]*$"}},
     "score": {"type": ["number", "null"]},
     "probability": {"anyOf": [{"type": "number", "minimum": 0, "maximum": 1}, {"type": "null"}],
                     "description": "只有校準後才可填；未校準請填 score"}},
    {"allOf": [
        # 有候選或支持時，至少一個候選與一個匹配
        {"if": {"properties": {"evidence_status": {"enum": ["CANDIDATE", "SUPPORTED"]}}},
         "then": {"properties": {"candidate_ids": {"minItems": 1}, "matches": {"minItems": 1}}}},
        # 沒有可靠匹配時不得列候選
        {"if": {"properties": {"evidence_status": {"enum": ["INSUFFICIENT", "UNRESOLVED", "NO_ERROR_OBSERVED"]}}},
         "then": {"properties": {"candidate_ids": {"maxItems": 0}, "matches": {"maxItems": 0}}}},
        # KU 不明只能是 INSUFFICIENT 或 UNRESOLVED，且 ku_version 也是 null
        {"if": {"properties": {"ku_id": {"type": "null"}}},
         "then": {"properties": {"evidence_status": {"enum": ["INSUFFICIENT", "UNRESOLVED"]},
                                 "ku_version": {"type": "null"}}}},
        {"if": {"properties": {"ku_id": {"type": "string"}}},
         "then": {"properties": {"ku_version": KU_VER}}}]})

ITEM = {"type": "object", "additionalProperties": False,
        "required": ["item_id", "source", "origin", "template_id", "validation_ref"],
        "properties": {"item_id": ID, "source": {"enum": ["targeted", "ordinary"]},
                       "origin": {"enum": ["shared", "local"]}, "template_id": ID,
                       "target_rule_id": {"anyOf": [RULE_ID, {"type": "null"}]},
                       "validation_ref": ID}}
S["practice_plan"] = base("practice_plan", "兩題練習計畫",
    ["plan_id", "source_diagnosis_id", "mode", "budget", "pool_version", "items", "fallback_reason", "deadline"],
    {"plan_id": ID, "source_diagnosis_id": ID,
     "mode": {"enum": ["TARGETED", "MIXED", "KU_ONLY", "FALLBACK_TEACHING"]},
     "budget": {"const": 2},
     "pool_version": SEMVER,
     "items": {"type": "array", "maxItems": 2, "items": ITEM},
     "fallback_reason": {"enum": [None, "ONE_TARGETED_VALID", "NO_TARGETED_VALID", "NO_VALID_PAIR", "TIMEOUT", "KU_UNKNOWN"]},
     "deadline": DATETIME_TZ},
    {"allOf": [
        # 2 題針對題
        {"if": {"properties": {"mode": {"const": "TARGETED"}}},
         "then": {"properties": {"fallback_reason": {"const": None},
                                 "items": {"minItems": 2, "items": {"properties": {"source": {"const": "targeted"}}}}}}},
        # 1 題針對題＋1 題一般同 KU 題
        {"if": {"properties": {"mode": {"const": "MIXED"}}},
         "then": {"properties": {"fallback_reason": {"const": "ONE_TARGETED_VALID"},
                                 "items": {"minItems": 2,
                                           "contains": {"properties": {"source": {"const": "targeted"}}},
                                           "minContains": 1, "maxContains": 1}}}},
        # 2 題一般同 KU 題
        {"if": {"properties": {"mode": {"const": "KU_ONLY"}}},
         "then": {"properties": {"fallback_reason": {"enum": [None, "NO_TARGETED_VALID", "TIMEOUT"]},
                                 "items": {"minItems": 2, "items": {"properties": {"source": {"const": "ordinary"}}}}}}},
        # 回原教學：不出題，必須寫原因
        {"if": {"properties": {"mode": {"const": "FALLBACK_TEACHING"}}},
         "then": {"properties": {"items": {"maxItems": 0},
                                 "fallback_reason": {"enum": ["NO_VALID_PAIR", "TIMEOUT", "KU_UNKNOWN"]}}}}]})

OUT.mkdir(parents=True, exist_ok=True)
for name, s in S.items():
    (OUT / f"{name}.schema.json").write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", len(S), "schemas to", OUT)
