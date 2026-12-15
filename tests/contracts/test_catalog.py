"""W04：正式目錄（db/catalog/catalog.jsonl）每一條都要符合 misconception 契約，且與支援矩陣、規則實作一致。"""
import csv
import json
from pathlib import Path

from engine.contracts import validate
from engine.rules import RULES

ROOT = Path(__file__).resolve().parents[2]
CATALOG = [json.loads(l) for l in (ROOT / "db/catalog/catalog.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
SUPPORT = {r["catalog_id"]: r for r in csv.DictReader(open(ROOT / "db/catalog/support_matrix.csv", encoding="utf-8-sig"))}
SOURCES = {r["source_id"] for r in csv.DictReader(open(ROOT / "db/catalog/sources.csv", encoding="utf-8-sig"))}


def test_catalog_entries_follow_contract():
    bad = {m["rule_id"]: [i.to_dict() for i in validate("misconception", m)] for m in CATALOG}
    assert not {k: v for k, v in bad.items() if v}


def test_catalog_size_and_unique_ids():
    ids = [m["rule_id"] for m in CATALOG]
    assert len(ids) == 120 and len(set(ids)) == 120


def test_every_source_ref_exists():
    missing = {m["rule_id"]: [s for s in m["source_refs"] if s not in SOURCES] for m in CATALOG}
    assert not {k: v for k, v in missing.items() if v}


def test_executable_entries_have_implemented_rules():
    executable = {m["rule_id"] for m in CATALOG if m["support_status"] == "executable"}
    assert executable == set(RULES)
    for rid in executable:
        assert SUPPORT[rid]["support_status"] == "executable"
        assert SUPPORT[rid]["rule_version"] == RULES[rid].version


def test_candidate_count_not_inflated():
    # 目錄條數不能冒充已驗證規則數
    assert sum(m["support_status"] == "validated" for m in CATALOG) == 0
