"""會考誘答紀錄（xlsx）→ CSV。選答百分比是全國聚合資料，只作題目層級的證據，不當個人診斷標準。"""
import csv, sys, openpyxl
src, out = sys.argv[1], sys.argv[2]
ws = openpyxl.load_workbook(src).active
rows = []; cur = {}
for r in ws.iter_rows(min_row=2, values_only=True):
    if not r[5]: continue
    if r[1]:
        cur = dict(year=str(r[0]), q=int(r[1]), unit=r[2], concept=r[3], summary=r[4])
    note = r[14] or ""
    adj = ""
    if "研究生裁定" in note:
        i = note.index("研究生裁定"); adj = note[i:].split("；")[0].replace("研究生裁定：", ""); note = (note[:i] + note[i:].replace("研究生裁定：" + adj, "")).strip("；")
    import re
    cid = re.sub(r"（.*?）", "", (r[9] or "").replace("—", "")).replace("；", ";").strip()
    rows.append([f"CAP{cur['year']}_{cur['q']:02d}", cur["year"], cur["q"], cur["unit"], cur["concept"], cur["summary"], r[5], r[6],
                 "1" if r[7] == "正答" else "0", r[8] or "", cid, (r[10] or "").replace("—", ""), "1" if r[11] == "是" else "0",
                 r[12], r[13], "aggregate_only", "E2（選答比例）；錯誤算法為推測（E4）", adj, note])
H = ["source_id", "year", "q", "unit", "concept", "summary", "option", "option_text", "is_correct", "inferred_algorithm",
     "catalog_id", "nature_type", "new_candidate", "pct_all", "pct_low", "data_level", "evidence_level", "adjudication", "note"]
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(H); w.writerows(rows)
print(len(rows), "rows")
for r in rows: print(r[0], r[6], r[8], r[10], r[13], r[14], "|", r[17], "|", r[18][:30])
