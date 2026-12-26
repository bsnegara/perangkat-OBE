#!/usr/bin/env python3
"""Menggabungkan beberapa hasil.json menjadi rekap ketercapaian CPL prodi (Excel berumus).

Capaian CPL prodi = jumlah(rata-rata x sks x bobot CPL di mata kuliah) / jumlah(sks x bobot).
"""
import argparse
import json

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter as L

from buku_nilai import tulis

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("hasil", nargs="+", help="hasil.json dari tiap mata kuliah")
p.add_argument("--target", type=float, help="target rata-rata CPL; bila kosong, status tidak dinilai")
p.add_argument("--keluar", default="Rekap-CPL-Prodi.xlsx")
a = p.parse_args()

mk = [json.load(open(x, encoding="utf-8")) for x in a.hasil]
kode = [(m["kode"], m.get("tahun_akademik")) for m in mk]
for k in {k for k in kode if kode.count(k) > 1}:
    print(f"PERHATIAN {k[0]} {k[1]} masuk {kode.count(k)} kali; bila itu kelas paralel tidak apa-apa")
if len({m["ambang"] for m in mk}) > 1:
    print("PERHATIAN ambang tiap mata kuliah berbeda, jadi persentase mahasiswa tidak setara")
teks = {}
for m in mk:
    for c in m["cpl"]:
        if teks.setdefault(c["kode"], c["teks"]).strip() != c["teks"].strip():
            print(f"PERHATIAN rumusan {c['kode']} di {m['mk']} berbeda dengan mata kuliah lain")

wb = Workbook()
ws = wb.active
ws.title = "Rekap"
ws["A1"], ws["A1"].font = "Rekap ketercapaian CPL program studi", Font(bold=True, size=13)
ws["A2"] = "Rata-rata berbobot: sks mata kuliah x bobot CPL di mata kuliah. Hanya mencakup mata kuliah yang tercantum."
wd = wb.create_sheet("Data")
for k, t in enumerate(["CPL", "Mata kuliah", "Kode", "Tahun", "sks", "Bobot CPL (%)", "Rata-rata", "Dinilai", "Mencapai ambang", "Bobot gabungan"], 1):
    tulis(wd, 1, k, t, kepala=True)
r = 2
for m in mk:
    for c in m["cpl"]:
        if c["rata"] is None:
            print(f"PERHATIAN {c['kode']} di {m['mk']} belum dinilai, dilewati")
            continue
        for k, v in enumerate([c["kode"], m["mk"], m["kode"], m.get("tahun_akademik"), m["sks"], c["bobot"], c["rata"], c["dinilai"], c["capai"], f"=E{r}*F{r}"], 1):
            tulis(wd, r, k, v, fmt="0.0" if k == 7 else None)
        r += 1
x = r - 1
for k, t in enumerate(["CPL", "Rumusan", "Jumlah MK", "Capaian", "% mahasiswa mencapai ambang", f"Status rata-rata (target {a.target:g})" if a.target else "Status"], 1):
    tulis(ws, 4, k, t, kepala=True)
for i, c in enumerate(sorted(teks), 5):
    rg = lambda k: f"Data!${k}$2:${k}${x}"
    tulis(ws, i, 1, c)
    tulis(ws, i, 2, teks[c], rata="left")
    tulis(ws, i, 3, f"=COUNTIF({rg('A')},A{i})")
    tulis(ws, i, 4, f'=IF(C{i}=0,"",SUMPRODUCT(({rg("A")}=A{i})*{rg("G")}*{rg("J")})/SUMIF({rg("A")},A{i},{rg("J")}))', fmt="0.0")
    tulis(ws, i, 5, f'=IF(C{i}=0,"",SUMIF({rg("A")},A{i},{rg("I")})/SUMIF({rg("A")},A{i},{rg("H")})*100)', fmt="0.0")
    tulis(ws, i, 6, f'=IF(D{i}="","Belum dinilai",IF(D{i}>={a.target},"Tercapai","Belum tercapai"))' if a.target else "Target belum diisi")
wm = wb.create_sheet("Peta CPL-MK")
tulis(wm, 1, 1, "Mata kuliah", kepala=True)
for k, c in enumerate(sorted(teks), 2):
    tulis(wm, 1, k, c, kepala=True)
for i, m in enumerate(mk, 2):
    tulis(wm, i, 1, f"{m['kode']} {m['mk']} ({m.get('tahun_akademik') or '-'})", rata="left")
    ada = {c["kode"]: c["bobot"] for c in m["cpl"]}
    for k, c in enumerate(sorted(teks), 2):
        tulis(wm, i, k, ada.get(c))
for s, lebar in ((ws, (12, 70, 11, 11, 18, 18)), (wd, (12, 34, 12, 14, 7, 13, 11, 10, 12, 12)), (wm, (44,) + (12,) * len(teks))):
    for k, w in enumerate(lebar, 1):
        s.column_dimensions[L(k)].width = w
wb.save(a.keluar)
print(f"Dibuat: {a.keluar} dari {len(mk)} mata kuliah, {len(teks)} CPL")
