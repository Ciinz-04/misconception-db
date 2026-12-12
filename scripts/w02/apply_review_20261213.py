"""套用研究生 2026-12-13 確認的 KU 對應審定（A、B 組）。
輸入：研究生在 Numbers 審過後輸出的 CSV（第 1 列是表名，第 2 列是欄名）。
輸出：覆寫 db/catalog/ku_mapping.csv、support_matrix.csv，並在 reconciliation.csv 記錄 PM-06、PM-07 的拆分。
C 組（第 13–23 項）仍為 draft，待下一輪討論。"""
import csv, glob, json, sys
SRC = sys.argv[1]
ROOT = sys.argv[2] if len(sys.argv) > 2 else "."
DATE = "2026-12-13"
KU = {k["ku_id"]: k["name"] for p in glob.glob(f"{ROOT}/data/raw/ku/ku_v2/*.json") for k in json.load(open(p, encoding="utf-8"))}
rows = list(csv.reader(open(SRC, encoding="utf-8-sig")))
assert rows[0] == ["ku_mapping"], rows[0]
H, rows = rows[1], rows[2:]
C = {h: i for i, h in enumerate(H)}
for r in rows:
    if r[C["review_status"]].lower() == "reviewed": r[C["review_status"]] = "reviewed"

def get(cid): return [r for r in rows if r[C["catalog_id"]] == cid]
def mk(cid, belief, typ, ku, role, status="reviewed", note=""):
    return [cid, belief, typ, ku, KU[ku], role, "ku_v2", "mapped", status, note]
def replace(cid, new):
    global rows
    i = next(n for n, r in enumerate(rows) if r[C["catalog_id"]] == cid)
    rows = [r for r in rows if r[C["catalog_id"]] != cid]
    rows[i:i] = new
def keep_status(cid, ku):
    r = [x for x in get(cid) if x[C["ku_id"]] == ku]
    return r[0][C["review_status"]] if r else "draft"

b = {cid: get(cid)[0][C["belief"]] for cid in {r[C["catalog_id"]] for r in rows}}
t = {cid: get(cid)[0][C["nature_type"]] for cid in b}
# A1 EQ-07a、A2 EQ-07b：A-7-1-4 升 primary；A-8 那列屬 C 組，保留原狀態
replace("EQ-07a", [mk("EQ-07a", b["EQ-07a"], t["EQ-07a"], "A-7-1-4", "primary"),
                   mk("EQ-07a", b["EQ-07a"], t["EQ-07a"], "N-7-4-2", "secondary"),
                   mk("EQ-07a", b["EQ-07a"], t["EQ-07a"], "A-8-1-1", "secondary", keep_status("EQ-07a", "A-8-1-1"))])
replace("EQ-07b", [mk("EQ-07b", b["EQ-07b"], t["EQ-07b"], "A-7-1-4", "primary"),
                   mk("EQ-07b", b["EQ-07b"], t["EQ-07b"], "N-7-4-3", "secondary"),
                   mk("EQ-07b", b["EQ-07b"], t["EQ-07b"], "A-8-3-1", "secondary", keep_status("EQ-07b", "A-8-3-1"))])
# A3 EQ-10b：維持 A-7-1-4 primary；A-7-3-1 屬 C 組
replace("EQ-10b", [mk("EQ-10b", b["EQ-10b"], t["EQ-10b"], "A-7-1-4", "primary"),
                   mk("EQ-10b", b["EQ-10b"], t["EQ-10b"], "A-7-3-1", "secondary", keep_status("EQ-10b", "A-7-3-1"))])
# A4 EQ-13b：加 A-7-1-1
replace("EQ-13b", [mk("EQ-13b", b["EQ-13b"], t["EQ-13b"], "A-7-1-4", "primary"),
                   mk("EQ-13b", b["EQ-13b"], t["EQ-13b"], "A-7-1-1", "secondary")])
# A5 EQ-15：A-7-2-1 primary，A-7-1-2 secondary
replace("EQ-15", [mk("EQ-15", b["EQ-15"], t["EQ-15"], "A-7-2-1", "primary"),
                  mk("EQ-15", b["EQ-15"], t["EQ-15"], "A-7-1-2", "secondary")])
# A6 FR-08：N-7-3-7 primary，N-7-3-6 secondary，刪 N-7-3-4
replace("FR-08", [mk("FR-08", b["FR-08"], t["FR-08"], "N-7-3-7", "primary"),
                  mk("FR-08", b["FR-08"], t["FR-08"], "N-7-3-6", "secondary")])
# A7 FR-10a：維持 N-7-3-5
replace("FR-10a", [mk("FR-10a", b["FR-10a"], t["FR-10a"], "N-7-3-5", "primary", note="錯在分數乘法的意義；KU v2 沒有更細的知識點")])
# A8 LS-01：A-7-5-2 primary
replace("LS-01", [mk("LS-01", b["LS-01"], t["LS-01"], "A-7-5-2", "primary"),
                  mk("LS-01", b["LS-01"], t["LS-01"], "A-7-5-1", "secondary")])
# A9 GR-03：維持 A-7-6-2，不加 A-7-4-1；描述補括號
gr3 = b["GR-03"] + "（例：不會畫 y = −4 的圖形）"
replace("GR-03", [mk("GR-03", gr3, t["GR-03"], "A-7-6-2", "primary")])
# A10 QE-05：A-8-7-2 primary，N-8-1-1 secondary
replace("QE-05", [mk("QE-05", b["QE-05"], t["QE-05"], "A-8-7-2", "primary"),
                  mk("QE-05", b["QE-05"], t["QE-05"], "N-8-1-1", "secondary")])
# A11 GM-02：S-9-5-1 primary
replace("GM-02", [mk("GM-02", b["GM-02"], t["GM-02"], "S-9-5-1", "primary"),
                  mk("GM-02", b["GM-02"], t["GM-02"], "S-9-5-2", "secondary")])
# A12 PM-06、PM-07 各拆成加減與乘法兩條
SPLIT = {"PM-06": [("PM-06a", "兩多項式相加減，次數也跟著相加減（3 次＋2 次＝5 次，3 次－2 次＝1 次）", "A-8-3-1"),
                   ("PM-06b", "兩多項式相乘，次數也相乘（3 次×2 次＝6 次）", "A-8-3-2")],
         "PM-07": [("PM-07a", "兩多項式相加減，次數取較小的", "A-8-3-1"),
                   ("PM-07b", "兩多項式相乘，次數取較大的", "A-8-3-2")]}
for old, parts in SPLIT.items():
    replace(old, [mk(n, bl, t[old], ku, "primary") for n, bl, ku in parts])
# B 組：9 條國小先備維持 unmapped
for cid in ["FR-01", "FR-02", "FR-03", "FR-04", "FR-07", "FR-09", "FR-12", "EQS-02", "GM-01"]:
    for r in get(cid):
        assert r[C["mapping_status"]] == "unmapped", cid
        r[C["review_status"]] = "reviewed"
# 清掉研究生的暫時備註（已轉成上面的決定）
TMP = {"去括號", "分配律", "意義", "以文字符號代表數", "主", "約分與擴分", "分數", "加減消去", "拆"}
for r in rows:
    if r[C["note"]] in TMP: r[C["note"]] = ""

# 檢查
for r in rows:
    if r[C["ku_id"]]: assert r[C["ku_id"]] in KU, r
ids = list(dict.fromkeys(r[C["catalog_id"]] for r in rows))
for cid in ids:
    rs = get(cid)
    if rs[0][C["mapping_status"]] == "mapped":
        assert sum(r[C["role"]] == "primary" for r in rs) == 1, cid
assert len(ids) == 120, len(ids)
with open(f"{ROOT}/db/catalog/ku_mapping.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(H); w.writerows(rows)

# support_matrix：PM-06、PM-07 換成拆分後的 4 條；GR-03 描述同步
sm = list(csv.reader(open(f"{ROOT}/db/catalog/support_matrix.csv", encoding="utf-8-sig")))
out = [sm[0]]
for r in sm[1:]:
    if r[0] in SPLIT:
        out += [[n, bl, r[2], "catalog_candidate", "", "", "", ""] for n, bl, _ in SPLIT[r[0]]]
    elif r[0] == "GR-03":
        out.append([r[0], gr3] + r[2:])
    else:
        out.append(r)
assert len(out) - 1 == 120
with open(f"{ROOT}/db/catalog/support_matrix.csv", "w", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerows(out)

# reconciliation：記錄拆分
rc = list(csv.reader(open(f"{ROOT}/db/catalog/reconciliation.csv", encoding="utf-8-sig")))
if not any(r[0] == "PM-06" for r in rc):
    for old, parts in SPLIT.items():
        for n, _, ku in parts:
            rc.append([old, n, "split", "", "加減與乘法是兩條不同的錯誤規則，對應不同 KU（" + ku + "）", "研究生", DATE, "+1"])
        rc.append([old, "", "split_parent", "", "原條目由拆出的子條目取代", "研究生", DATE, "-1"])
assert 121 + sum(int(r[-1]) for r in rc[1:]) == 120
with open(f"{ROOT}/db/catalog/reconciliation.csv", "w", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerows(rc)

from collections import Counter
print("catalog", len(ids), "rows", len(rows), Counter(r[C["review_status"]] for r in rows))
print("draft rows:")
for r in rows:
    if r[C["review_status"]] != "reviewed": print(" ", r[0], r[3], r[4], r[5])
