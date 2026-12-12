"""產生 tests/contracts/examples/：每種契約 3 個有效例、至少 3 個無效例，以及 expected.json（無效例預期違反的規則）。"""
import copy, json, sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "tests/contracts/examples")
EX, EXPECT = {}, {}


def add(kind, valid, invalid):
    EX[kind] = {"valid": valid, "invalid": invalid}


def mod(base, path, value, drop=False):
    o = copy.deepcopy(base); cur = o
    for k in path[:-1]: cur = cur[k]
    if drop: del cur[path[-1]]
    else: cur[path[-1]] = value
    return o


# ---------- misconception ----------
m1 = {"rule_id": "EQ-07b", "version": "0.1.0", "description": "括號前是負號，只要改第一項的符號",
      "source_refs": ["TH01", "TH02", "TH19", "CAP114_02"], "category": "T1", "secondary_category": None,
      "trigger_spec": {"description": "括號前是負號，且括號內有兩項以上、第二項不為 0"},
      "counterexamples": [{"input": "-(x)", "why_not_triggered": "括號內只有一項"},
                          {"input": "-(x+0)", "why_not_triggered": "第二項為 0，錯答等於正解"}],
      "support_status": "executable", "ku_refs": ["A-7-1-4", "N-7-4-3", "A-8-3-1"]}
m2 = {"rule_id": "QE-03", "version": "0.1.0", "description": "(a+b)² = a²+b²", "source_refs": ["TH13", "TH22"],
      "category": "T2", "trigger_spec": {"description": "a、b 皆不為 0", "old_rule": "(ab)² = a²b²（乘法的乘方可分配）"},
      "counterexamples": [], "support_status": "catalog_candidate"}
m3 = {"rule_id": "TC-02", "version": "0.1.0", "description": "外心一定在三角形內部", "source_refs": ["TH17"],
      "category": "T4", "trigger_spec": {"description": "鈍角或直角三角形"}, "counterexamples": [],
      "support_status": "reviewed_description", "ku_refs": ["S-9-8-1"]}
add("misconception", [m1, m2, m3], {
    "missing_rule_id": (mod(m1, ["rule_id"], None, drop=True), "required", ""),
    "empty_rule_id": (mod(m1, ["rule_id"], ""), "pattern", "rule_id"),
    "unknown_category": (mod(m1, ["category"], "T9"), "enum", "category"),
    "bad_version": (mod(m1, ["version"], "v1"), "pattern", "version"),
    "t2_without_old_rule": (mod(m2, ["trigger_spec"], {"description": "a、b 皆不為 0"}), "required", "trigger_spec"),
    "executable_without_counterexample": (mod(m1, ["counterexamples"], []), "minItems", "counterexamples"),
    "t4_marked_executable": (mod(m3, ["support_status"], "executable"), "enum", "category"),
    "no_source": (mod(m1, ["source_refs"], []), "minItems", "source_refs"),
})

# ---------- mc_instance ----------
i1 = {"instance_id": "A-7-1-4#EQ-07b", "ku_id": "A-7-1-4", "ku_version": "ku_v2", "rule_id": "EQ-07b",
      "rule_version": "0.1.0", "step_desc": "去括號", "step_id": None, "validation_ref": "VAL-EQ-07b-0001"}
i2 = {"instance_id": "N-7-4-3#EQ-07b", "ku_id": "N-7-4-3", "ku_version": "ku_v2", "rule_id": "EQ-07b",
      "rule_version": "0.1.0", "step_desc": "去括號（數的計算）", "step_id": "step-remove-parentheses", "validation_ref": None}
i3 = {"instance_id": "A-7-3-1#EQ-08a", "ku_id": "A-7-3-1", "ku_version": "ku_v2", "rule_id": "EQ-08a",
      "rule_version": "0.1.0", "step_desc": "移項", "step_id": None, "validation_ref": None}
add("mc_instance", [i1, i2, i3], {
    "missing_ku_id": (mod(i1, ["ku_id"], None, drop=True), "required", ""),
    "unknown_ku_version": (mod(i1, ["ku_version"], "ku_v1"), "enum", "ku_version"),
    "bad_rule_version": (mod(i1, ["rule_version"], "1.0"), "pattern", "rule_version"),
    "made_up_ku_id": (mod(i1, ["ku_id"], "ALG-001"), "pattern", "ku_id"),
    "step_id_missing_not_null": (mod(i1, ["step_id"], None, drop=True), "required", ""),
})

# ---------- item_template ----------
t1 = {"template_id": "TPL-NEG-PAREN-01", "family_id": "FAM-NEG-PAREN", "ku_id": "A-7-1-4", "ku_version": "ku_v2",
      "stem": "化簡 {a}x - ({b}x - {c})",
      "parameters": {"a": {"type": "int", "min": 2, "max": 9}, "b": {"type": "int", "min": 1, "max": 9},
                     "c": {"type": "int", "min": 1, "max": 9}},
      "domain": ["a != b"], "correct_solver": "solve_neg_paren", "difficulty_tag": "easy",
      "rule_predictors": [{"rule_id": "EQ-07b", "rule_version": "0.1.0", "predictor": "pred_eq07b"},
                          {"rule_id": "NG-04", "rule_version": "0.1.0", "predictor": "pred_ng04"}],
      "validator": "validate_linear_simplify"}
t2 = {"template_id": "TPL-DIST-01", "family_id": "FAM-DIST", "ku_id": "A-7-1-4", "ku_version": "ku_v2",
      "parameters": {"a": {"type": "int", "min": 2, "max": 9}, "c": {"type": "int", "min": 1, "max": 9, "exclude": [0]}},
      "domain": [], "correct_solver": "solve_dist", "difficulty_tag": "easy",
      "rule_predictors": [{"rule_id": "EQ-07a", "rule_version": "0.1.0", "predictor": "pred_eq07a"}],
      "validator": "validate_linear_simplify"}
t3 = {"template_id": "TPL-MOVE-01", "family_id": "FAM-MOVE", "ku_id": "A-7-3-1", "ku_version": "ku_v2",
      "stem": "解 x + {c} = {d}",
      "parameters": {"c": {"type": "int", "min": 1, "max": 20}, "d": {"type": "int", "min": -20, "max": 20}},
      "domain": ["c != 0"], "correct_solver": "solve_move", "difficulty_tag": "medium",
      "rule_predictors": [], "validator": "validate_linear_equation"}
add("item_template", [t1, t2, t3], {
    "missing_template_id": (mod(t1, ["template_id"], None, drop=True), "required", ""),
    "unknown_difficulty": (mod(t1, ["difficulty_tag"], "very_hard"), "enum", "difficulty_tag"),
    "unknown_ku_version": (mod(t1, ["ku_version"], "ku_v9"), "enum", "ku_version"),
    "predictor_bad_rule_version": (mod(t1, ["rule_predictors", 0, "rule_version"], "latest"), "pattern", "rule_predictors/0/rule_version"),
    "no_parameters": (mod(t1, ["parameters"], {}), "minProperties", "parameters"),
})

# ---------- attempt ----------
a1 = {"event_id": "EV-0001", "learner_id": "L-001", "question_id": "Q-114-02", "attempt_id": "AT-0001", "batch_id": "B-0001",
      "timestamp": "2026-12-13T10:15:00+08:00", "submission_status": "submitted",
      "raw_lines": ["(5x^2-2x)-(4-3x)", "=5x^2-2x-4-3x", "=5x^2-5x-4"],
      "quality": {"status": "ok", "confidence": 0.94, "flags": []},
      "hint_seen": False, "answer_seen": False, "parent_attempt_id": None}
a2 = mod(a1, ["event_id"], "EV-0002"); a2.update(attempt_id="AT-0002", submission_status="blank", raw_lines=[], quality=None)
a3 = mod(a1, ["event_id"], "EV-0003"); a3.update(attempt_id="AT-0003", submission_status="missing", raw_lines=None, quality=None)
a4 = mod(a1, ["event_id"], "EV-0004"); a4.update(attempt_id="AT-0004", submission_status="unsubmitted", raw_lines=None, quality=None)
a5 = mod(a1, ["event_id"], "EV-0005"); a5.update(attempt_id="AT-0005", hint_seen=True, parent_attempt_id="AT-0001",
                                                 timestamp="2026-12-13T02:20:00Z")
add("attempt", [a1, a2, a3, a4, a5], {
    "missing_event_id": (mod(a1, ["event_id"], None, drop=True), "required", ""),
    "empty_learner_id": (mod(a1, ["learner_id"], ""), "minLength", "learner_id"),
    "unknown_status": (mod(a1, ["submission_status"], "done"), "enum", "submission_status"),
    "timestamp_without_timezone": (mod(a1, ["timestamp"], "2026-12-13T10:15:00"), "pattern", "timestamp"),
    "blank_with_content": (mod(a2, ["raw_lines"], ["x=3"]), "maxItems", "raw_lines"),
    "missing_disguised_as_blank": (mod(a3, ["raw_lines"], []), "type", "raw_lines"),
    "unsubmitted_with_content": (mod(a4, ["raw_lines"], ["x=3"]), "type", "raw_lines"),
    "submitted_without_lines": (mod(a1, ["raw_lines"], []), "minItems", "raw_lines"),
    "submitted_without_quality": (mod(a1, ["quality"], None), "type", "quality"),
})

# ---------- diagnosis_event ----------
d1 = {"diagnosis_id": "DG-0001", "source_event_id": "EV-0001", "ku_id": "A-8-3-1", "ku_version": "ku_v2",
      "catalog_version": "0.1.0", "parser_version": "0.1.0", "evidence_status": "CANDIDATE",
      "candidate_ids": ["EQ-07b"], "matches": [{"rule_id": "EQ-07b", "rule_version": "0.1.0", "transition_index": 0, "match_type": "step"}],
      "counterevidence": [], "reason_codes": ["SINGLE_RELIABLE_MATCH"], "score": None, "probability": None}
d2 = {"diagnosis_id": "DG-0002", "source_event_id": "EV-0002", "ku_id": "A-8-3-1", "ku_version": "ku_v2",
      "catalog_version": "0.1.0", "parser_version": "0.1.0", "evidence_status": "INSUFFICIENT",
      "candidate_ids": [], "matches": [], "counterevidence": [], "reason_codes": ["BLANK"], "score": None, "probability": None}
d3 = {"diagnosis_id": "DG-0003", "source_event_id": "EV-0009", "ku_id": None, "ku_version": None,
      "catalog_version": "0.1.0", "parser_version": "0.1.0", "evidence_status": "UNRESOLVED",
      "candidate_ids": [], "matches": [], "counterevidence": [], "reason_codes": ["UNRESOLVED_KU"], "score": None, "probability": None}
add("diagnosis_event", [d1, d2, d3], {
    "missing_source_event_id": (mod(d1, ["source_event_id"], None, drop=True), "required", ""),
    "unknown_evidence_status": (mod(d1, ["evidence_status"], "CONFIRMED"), "enum", "evidence_status"),
    "unknown_ku_version": (mod(d1, ["ku_version"], "ku_v1"), "enum", "ku_version"),
    "candidate_without_match": (mod(d1, ["matches"], []), "minItems", "matches"),
    "no_ku_but_candidate": (mod(d1, ["ku_id"], None) | {"ku_version": None}, "enum", "evidence_status"),
    "insufficient_with_candidates": (mod(d2, ["candidate_ids"], ["EQ-07b"]), "maxItems", "candidate_ids"),
    "probability_out_of_range": (mod(d1, ["probability"], 1.5), "maximum", "probability"),
})

# ---------- practice_plan ----------
it_t = lambda n, r: {"item_id": f"IT-{n}", "source": "targeted", "origin": "local", "template_id": "TPL-NEG-PAREN-01",
                     "target_rule_id": r, "validation_ref": f"VAL-IT-{n}"}
it_o = lambda n: {"item_id": f"IT-{n}", "source": "ordinary", "origin": "shared", "template_id": "TPL-ORD-01",
                  "target_rule_id": None, "validation_ref": f"VAL-IT-{n}"}
p1 = {"plan_id": "PP-0001", "source_diagnosis_id": "DG-0001", "mode": "TARGETED", "budget": 2, "pool_version": "0.1.0",
      "items": [it_t(1, "EQ-07b"), it_t(2, "EQ-07b")], "fallback_reason": None, "deadline": "2026-12-13T10:15:03+08:00"}
p2 = dict(p1, plan_id="PP-0002", mode="MIXED", items=[it_t(3, "EQ-07b"), it_o(4)], fallback_reason="ONE_TARGETED_VALID")
p3 = dict(p1, plan_id="PP-0003", source_diagnosis_id="DG-0003", mode="FALLBACK_TEACHING", items=[], fallback_reason="KU_UNKNOWN")
p4 = dict(p1, plan_id="PP-0004", source_diagnosis_id="DG-0002", mode="KU_ONLY", items=[it_o(5), it_o(6)], fallback_reason=None)
add("practice_plan", [p1, p2, p3, p4], {
    "missing_plan_id": (mod(p1, ["plan_id"], None, drop=True), "required", ""),
    "unknown_mode": (mod(p1, ["mode"], "RANDOM"), "enum", "mode"),
    "budget_three": (mod(p1, ["budget"], 3), "const", "budget"),
    "bad_pool_version": (mod(p1, ["pool_version"], "v0.1"), "pattern", "pool_version"),
    "three_items": (mod(p1, ["items"], [it_t(1, "EQ-07b"), it_t(2, "EQ-07b"), it_t(7, "EQ-07b")]), "maxItems", "items"),
    "targeted_with_one_item": (mod(p1, ["items"], [it_t(1, "EQ-07b")]), "minItems", "items"),
    "mixed_with_two_targeted": (mod(p2, ["items"], [it_t(3, "EQ-07b"), it_t(8, "EQ-07b")]), "maxContains", "items"),
    "fallback_without_reason": (mod(p3, ["fallback_reason"], None), "enum", "fallback_reason"),
})

OUT.mkdir(parents=True, exist_ok=True)
for kind, d in EX.items():
    (OUT / kind).mkdir(exist_ok=True)
    for n, obj in enumerate(d["valid"], 1):
        (OUT / kind / f"valid_{n}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, (obj, validator, path) in d["invalid"].items():
        (OUT / kind / f"invalid_{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        EXPECT[f"{kind}/invalid_{name}.json"] = {"validator": validator, "path": path}
(OUT / "expected.json").write_text(json.dumps(EXPECT, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print({k: (len(v["valid"]), len(v["invalid"])) for k, v in EX.items()})
