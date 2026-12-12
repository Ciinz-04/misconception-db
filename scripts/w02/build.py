"""W02：由 P1.2 紀錄表與 KU v2 產生 db/catalog 下的 CSV 與 KU 對應初稿。"""
import csv, json, glob, hashlib, os, re, sys
import openpyxl

XLSX, KUDIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
KU_VERSION = "ku_v2"
TODAY = "2026-12-12"
os.makedirs(f"{OUT}/db/catalog", exist_ok=True)
os.makedirs(f"{OUT}/data/raw/ku/{KU_VERSION}", exist_ok=True)
os.makedirs(f"{OUT}/data/derived", exist_ok=True)

def w(path, header, rows):
    with open(f"{OUT}/{path}", "w", newline="", encoding="utf-8-sig") as f:
        cw = csv.writer(f); cw.writerow(header); cw.writerows(rows)

# ---------- KU ----------
KU = {}; files = []
for p in sorted(glob.glob(f"{KUDIR}/*.json")):
    raw = open(p, "rb").read()
    data = json.loads(raw)
    name = os.path.basename(p)
    open(f"{OUT}/data/raw/ku/{KU_VERSION}/{name}", "wb").write(raw)
    files.append({"file": name, "sha256": hashlib.sha256(raw).hexdigest(), "n_ku": len(data)})
    for k in data:
        assert k["ku_id"] not in KU, k["ku_id"]
        KU[k["ku_id"]] = dict(k, _file=name)
json.dump({"ku_version": KU_VERSION, "received": TODAY, "provider": "第二位同學",
           "n_ku": len(KU), "files": files,
           "note": "原檔照收，不改內容、不自創正式 ID；檔內沒有版本欄，以資料夾名 ku_v2 加 SHA256 識別版本。"},
          open(f"{OUT}/data/raw/ku/ku_manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
def grade(kid):
    g = kid.split("-")[1]; return f"G{g}"
w("data/derived/ku_index.csv", ["ku_id", "ku_version", "name", "domain", "grade", "file", "n_examples_pos", "n_examples_neg"],
  [[k, KU_VERSION, v["name"], k[0], grade(k), v["_file"], len(v["positive_examples"]), len(v["negative_examples"])] for k, v in KU.items()])

# ---------- P1.2 ----------
wb = openpyxl.load_workbook(XLSX)
detail = [r for r in wb["迷思明細"].iter_rows(min_row=2, values_only=True) if r[0]]
cls = [r for r in wb["分類結果"].iter_rows(min_row=2, values_only=True) if r[0]]
theses = [r for r in wb["論文紀錄"].iter_rows(min_row=2, values_only=True) if r[0]]
assert len(detail) == 121, len(detail)

def refs(s):
    s = s or ""
    ids = re.findall(r"TH\d\d", s)
    ids += ["CAP" + m.replace("-", "_") for m in re.findall(r"會考 ?(\d{3}-\d{2})", s)]
    return list(dict.fromkeys(ids))

# sources.csv
src = []
for t in theses:
    m = re.match(r"(.*)（([^（）]*)）$", t[4] or "")
    author, year = (m.group(1), m.group(2)) if m else (t[4], "")
    src.append([t[0], "thesis", t[5], author, year, "", t[3], t[2], f"全文：{t[12]}", t[13] or "", "pending_source" if "待補" in (t[4] or "") + (t[5] or "") else "ok"])
cap = sorted({x for r in detail for x in refs(r[11]) if x.startswith("CAP")})
for c in cap:
    y, q = c[3:].split("_")
    src.append([c, "cap_exam", f"{y} 年國中教育會考數學科第 {int(q)} 題", "心理與教育測驗研究發展中心", str(int(y) + 1911), "", "", "G9",
                "試題本與試題分析 PDF（有版權，不放 repo）", "", "ok"])
w("db/catalog/sources.csv", ["source_id", "type", "title", "author", "year", "pages", "unit", "grade", "location", "url", "status"], src)

# candidates.csv（121 條原文，不覆蓋）
cand = []
for r in detail:
    rid = refs(r[11])
    cand.append([r[0], r[0], r[1], r[2], r[3], r[4], r[5], r[6] or "", r[7] or "", r[8] or "", r[9] or "", r[10] or "",
                 ";".join(rid), r[11] or "", r[12] or "", "ok" if rid else "pending_source"])
w("db/catalog/candidates.csv", ["candidate_id", "original_id", "stage", "grade", "unit", "subtopic", "original_text", "example", "rate",
                                 "original_category", "buggy_rule_feasible", "seed_ref", "source_refs", "source_refs_raw", "pages", "source_status"], cand)

# 分類結果 → 目錄 118 條與差異帳
cat = [r for r in cls if r[10] in ("保留", "拆分")]
assert len(cat) == 118, len(cat)
rec = []
for r in cls:
    if r[10] == "拆分":
        rec.append([r[0], r[1], "split", "", f"原文含多個錯誤想法，拆成獨立條目；{r[12] or ''}", "研究生", "2026-11-19", "+1"])
    elif r[10] == "合併":
        rec.append([r[0], r[1], "merge", r[11], f"與 {r[11]} 錯誤操作與適用條件相同；{r[12] or ''}", "研究生", "2026-11-19", "-1"])
    elif r[10] == "需補資料":
        rec.append([r[0], r[1], "pending", "", f"錯誤樣態不夠具體，待回原文補資料；{r[12] or ''}", "研究生", "2026-11-19", "-1"])
splits = {r[0] for r in cls if r[10] == "拆分"}
# 拆分的原條目在 121 中算 1 條，拆出 n 條 → 淨增 n-1
for o in sorted(splits):
    rec.append([o, "", "split_parent", "", "原條目由拆出的子條目取代", "研究生", "2026-11-19", "-1"])
net = sum(int(x[-1]) for x in rec)
assert 121 + net == 118, (121, net)
w("db/catalog/reconciliation.csv", ["original_id", "catalog_id", "action", "merged_into", "reason", "reviewer", "date", "count_effect"], rec)

# unit_coverage.csv
units = [r for r in wb["單元索引"].iter_rows(min_row=2, values_only=True) if r[2] and r[2] != "合計"]
NO_ENTRY = ["指數與科學記號", "比與比例式", "一元一次不等式", "統計", "數列", "三角形的基本性質", "圓", "幾何與證明", "二次函數", "立體圖形"]
uc = []
for u in units:
    n_th = sum(1 for t in theses if t[3] == u[2]); n_c = sum(1 for r in detail if r[3] == u[2])
    uc.append([u[2], u[0], u[1], n_th, n_c, "has_candidates" if n_c else "no_candidates", u[5] or "", ""])
for u in NO_ENTRY:
    uc.append([u, "國中", "", 0, 0, "no_candidates", "", "國內碩博士論文（NDLTD）以單元名＋迷思／錯誤類型搜尋，尚未找到可用條目；不補造"])
w("db/catalog/unit_coverage.csv", ["unit", "stage", "grade", "n_theses", "n_candidates", "status", "note", "search_scope"], uc)

# ---------- KU 對應初稿（118 條目錄） ----------
from ku_map import MAP, UNMAPPED
km = []; ids = [r[1] for r in cat]
missing = [i for i in ids if i not in MAP and i not in UNMAPPED]; assert not missing, missing
extra = [i for i in list(MAP) + list(UNMAPPED) if i not in ids]; assert not extra, extra
belief = {r[1]: r[5] for r in cat}; ctype = {r[1]: r[6] for r in cat}
for i in ids:
    if i in MAP:
        for n, k in enumerate(MAP[i]):
            assert k in KU, (i, k)
            km.append([i, belief[i], ctype[i], k, KU[k]["name"], "primary" if n == 0 else "secondary", KU_VERSION, "mapped", "draft", ""])
    else:
        near, why = UNMAPPED[i]
        if near: assert near in KU, (i, near)
        km.append([i, belief[i], ctype[i], "", "", "", KU_VERSION, "unmapped", "draft", f"{why}" + (f"；最接近 {near} {KU[near]['name']}" if near else "")])
w("db/catalog/ku_mapping.csv", ["catalog_id", "belief", "nature_type", "ku_id", "ku_name", "role", "ku_version", "mapping_status", "review_status", "note"], km)

# support_matrix.csv（W02 只有目錄候選）
sm = [[i, belief[i], ctype[i], "catalog_candidate", "", "", "", ""] for i in ids]
w("db/catalog/support_matrix.csv", ["catalog_id", "belief", "nature_type", "support_status", "rule_id", "rule_version", "validated_version", "note"], sm)

print(json.dumps({"ku": len(KU), "candidates": len(cand), "class_rows": len(cls), "catalog": len(cat),
                  "reconciliation_net": net, "sources": len(src), "pending_source_cand": sum(1 for c in cand if c[-1] != "ok"),
                  "mapped": len({r[0] for r in km if r[7] == "mapped"}), "unmapped": len({r[0] for r in km if r[7] == "unmapped"}),
                  "units": len(uc)}, ensure_ascii=False))
