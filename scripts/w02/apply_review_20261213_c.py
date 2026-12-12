"""套用研究生 2026-12-13 確認的 C 組審定（接在 apply_review_20261213.py 之後執行）。"""
import csv, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = f"{ROOT}/db/catalog/ku_mapping.csv"
rows = list(csv.reader(open(P, encoding="utf-8-sig"))); H, rows = rows[0], rows[1:]
C = {h: i for i, h in enumerate(H)}
DROP = {("NG-03", "N-7-4-3"), ("GR-01b", "A-7-4-1"),
        ("EQ-16", "A-7-2-1"), ("EQ-16", "F-8-1-2"), ("EQ-19", "F-8-1-2")}
rows = [r for r in rows if (r[C["catalog_id"]], r[C["ku_id"]]) not in DROP]
out = []
for r in rows:
    if r[C["catalog_id"]] == "SM-01":
        r[C["ku_id"]] = r[C["ku_name"]] = r[C["role"]] = ""
        r[C["mapping_status"]] = "unmapped"
        r[C["note"]] = "T5 視覺判斷，不專屬特定 KU；出現在相似形與斜率題"
    r[C["review_status"]] = "reviewed"
    out.append(r)
ids = list(dict.fromkeys(r[0] for r in out))
for cid in ids:
    rs = [r for r in out if r[0] == cid]
    if rs[0][C["mapping_status"]] == "mapped":
        assert sum(r[C["role"]] == "primary" for r in rs) == 1, cid
    else:
        assert len(rs) == 1 and not rs[0][C["ku_id"]], cid
assert len(ids) == 120 and all(r[C["review_status"]] == "reviewed" for r in out)
with open(P, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(H); w.writerows(out)
from collections import Counter
print("catalog", len(ids), "rows", len(out), "mapped", sum(1 for c in ids if [r for r in out if r[0]==c][0][C["mapping_status"]]=="mapped"),
      "unmapped", sum(1 for c in ids if [r for r in out if r[0]==c][0][C["mapping_status"]]=="unmapped"), Counter(r[C["role"]] for r in out))
for cid in ["NG-03","GR-01b","SM-01","EQ-16","EQ-17","EQ-19"]:
    print([ (r[0],r[3],r[5],r[7]) for r in out if r[0]==cid])
