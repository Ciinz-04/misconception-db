"""W04 步驟 1：把目錄 120 條轉成正式格式（misconception 契約 v0.1.0），寫成 db/catalog/catalog.jsonl。
來源合併規則：拆分的子條目繼承原條目的來源；被合併的條目，其來源併入合併後的條目。
同時更新 support_matrix.csv：已實作並通過測試的規則標為 executable。"""
import csv, json, sys
from pathlib import Path
import openpyxl

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
CAT = ROOT / "db/catalog"
EXECUTABLE = {  # 規則 ID → (觸發條件, 反例)
    "EQ-07b": ("括號前是負號，括號內有兩項以上，且第一項以外的項不全為 0（只看最外層和式）",
               [{"input": "-(x)", "why_not_triggered": "括號內只有一項"},
                {"input": "-(x+0)", "why_not_triggered": "第二項為 0，錯答等於正解"},
                {"input": "5x+(2x-3)", "why_not_triggered": "括號前是加號"}]),
    "EQ-07a": ("常數乘以含兩項以上的括號，乘數不是 0 或 1，且這一項前面是加號（只看最外層和式）",
               [{"input": "1(x+2)", "why_not_triggered": "乘數為 1，錯答等於正解"},
                {"input": "3(x+0)", "why_not_triggered": "第二項為 0，錯答等於正解"},
                {"input": "x-4(2x+1)", "why_not_triggered": "這一項前面是減號，v0.1 不支援"}]),
    "EQ-08a": ("方程式左邊只有 x（係數 1）與一個不為 0 的常數項，右邊不含 x",
               [{"input": "x+0=7", "why_not_triggered": "常數為 0，錯答等於正解"},
                {"input": "2x+3=7", "why_not_triggered": "x 係數不是 1，模板尚未支援"},
                {"input": "x+y=7", "why_not_triggered": "左邊另一項不是常數"}]),
}

def rd(name):
    return list(csv.DictReader(open(CAT / name, encoding="utf-8-sig")))

cand = {r["original_id"]: [s for s in r["source_refs"].split(";") if s] for r in rd("candidates.csv")}
rec = rd("reconciliation.csv")
km = rd("ku_mapping.csv")
ws = openpyxl.load_workbook(ROOT / "sources/unit_notes/P1.2_單元論文紀錄.xlsx")["分類結果"]
cls = {r[1]: r for r in ws.iter_rows(min_row=2, values_only=True) if r[0]}

order = list(dict.fromkeys(r["catalog_id"] for r in km))
belief = {r["catalog_id"]: r["belief"] for r in km}
ntype = {r["catalog_id"]: r["nature_type"] for r in km}
kus = {}
for r in km:
    if r["ku_id"]:
        kus.setdefault(r["catalog_id"], []).append((r["role"] != "primary", r["ku_id"]))

# 來源：先依 P1.2 分類結果的原編號，再依差異帳處理拆分（含 12/13 的 PM 拆分）與合併
parent = {new: r[0] for new, r in cls.items()}
for r in rec:
    if r["action"] == "split" and r["catalog_id"]:
        parent[r["catalog_id"]] = r["original_id"]
src = {cid: list(cand.get(parent.get(cid, cid), [])) for cid in order}
for r in rec:
    if r["action"] == "merge" and r["merged_into"] in src:
        src[r["merged_into"]] += cand.get(r["original_id"], [])

# 會考誘答紀錄中已對應到目錄的選項，加入 CAP 來源（聚合選答率只當題目層級證據）
cap = list(csv.DictReader(open(ROOT / "sources/cap_exam/cap_distractors_111-115_linear_eq.csv", encoding="utf-8-sig")))
for r in cap:
    for cid in [x for x in r["catalog_id"].split(";") if x]:
        if cid in src:
            src[cid].append(r["source_id"])

# sources.csv 若缺少被引用的會考題，補上一列
srows = list(csv.reader(open(CAT / "sources.csv", encoding="utf-8-sig")))
have = {r[0] for r in srows[1:]}
for sid in sorted({x for v in src.values() for x in v if x.startswith("CAP")} - have):
    y, q = sid[3:].split("_")
    srows.append([sid, "cap_exam", f"{y} 年國中教育會考數學科第 {int(q)} 題", "心理與教育測驗研究發展中心", str(int(y) + 1911), "", "", "G9",
                  "試題本與試題分析 PDF（有版權，不放 repo）", "", "ok"])
with open(CAT / "sources.csv", "w", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerows(srows)

rows = []
for cid in order:
    # PM-06a 等 12/13 拆出的條目沿用原條目的分類列
    c = cls.get(cid) or cls.get(parent.get(cid, ""))
    old_rule, trig, sec = (c[8], c[9], c[7]) if c else (None, None, None)
    if cid in EXECUTABLE:
        trig, cex = EXECUTABLE[cid]
        status = "executable"
    else:
        cex, status = [], "catalog_candidate"
    ts = {"description": trig or "（待補）"}
    if ntype[cid] == "T2" or old_rule:
        ts["old_rule"] = old_rule
    sec = sec if sec in {f"T{i}" for i in range(1, 9)} else None
    rows.append({"rule_id": cid, "version": "0.1.0", "description": belief[cid],
                 "source_refs": list(dict.fromkeys(src[cid])) or ["pending_source"],
                 "category": ntype[cid], "secondary_category": sec, "trigger_spec": ts,
                 "counterexamples": cex, "support_status": status,
                 "ku_refs": [k for _, k in sorted(kus.get(cid, []), key=lambda x: x[0])]})

with open(CAT / "catalog.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

# support_matrix
sm = list(csv.reader(open(CAT / "support_matrix.csv", encoding="utf-8-sig")))
for r in sm[1:]:
    if r[0] in EXECUTABLE:
        r[3:8] = ["executable", r[0], "0.1.0", "", "engine/rules/representative.py；tests/unit/test_rules.py"]
with open(CAT / "support_matrix.csv", "w", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerows(sm)

from collections import Counter
print(len(rows), Counter(r["support_status"] for r in rows), "pending_source:", [r["rule_id"] for r in rows if r["source_refs"] == ["pending_source"]])
