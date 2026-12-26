#!/usr/bin/env python3
"""Membuat buku nilai Excel berumus: nilai akhir, ketercapaian Sub-CPMK, CPMK, dan CPL.

Satu kolom nilai untuk tiap pasangan asesmen dan Sub-CPMK. Isi 0 untuk tugas yang tidak
dikumpulkan; sel kosong berarti belum dinilai dan hasilnya belum dihitung.
"""
import argparse
import csv

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

import obe

KEPALA = PatternFill("solid", fgColor="DDE5EA")
MASUK = PatternFill("solid", fgColor="FFF9DB")
MERAH = PatternFill("solid", bgColor="F8D0CB")
GARIS = Border(*[Side(style="thin", color="A9B4BB")] * 4)
AWAL = 7  # baris mahasiswa pertama


def tulis(ws, r, k, v, kepala=False, fmt=None, isian=False, rata="center"):
    c = ws.cell(r, k, v)
    c.border = GARIS
    c.alignment = Alignment(horizontal=rata, vertical="center", wrap_text=True)
    if kepala:
        c.font, c.fill = Font(bold=True), KEPALA
    if isian:
        c.fill = MASUK
    if fmt:
        c.number_format = fmt
    return c


def baca_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        contoh = f.read(4096)
        f.seek(0)
        pemisah = ";" if contoh.count(";") > contoh.count(",") else ","
        return list(csv.DictReader(f, delimiter=pemisah))


def ke_angka(teks):
    teks = (teks or "").strip().replace(",", ".")
    return float(teks) if teks else None


def ambil_nilai(baris, ases, sub, kosong):
    for k in (f"{ases}:{sub}", ases):
        if k in baris:
            try:
                v = ke_angka(baris[k])
            except ValueError:
                raise SystemExit(f"Nilai bukan angka: {baris[k]!r} di kolom {k}, NIM {baris.get('NIM')}")
            if v is not None and not 0 <= v <= 100:
                raise SystemExit(f"Nilai di luar 0-100: {v} di kolom {k}, NIM {baris.get('NIM')}")
            return v
    kosong.add(f"{ases}:{sub}")
    return None


def buat(d, mahasiswa, keluar, baris_kosong=40):
    kol = obe.kolom_nilai(d)
    sub = obe.per_kode(d["sub"])
    cpmk = obe.per_kode(d["cpmk"])
    n = len(mahasiswa) or baris_kosong
    akhir = AWAL + n - 1
    wb = Workbook()

    # Pengaturan
    ws = wb.active
    ws.title = "Pengaturan"
    ws["A1"], ws["A1"].font = f"Buku nilai {d['mk'].get('nama', '')} ({d['mk'].get('tahun_akademik', '')})", Font(bold=True, size=13)
    for r, (k, v) in enumerate([("Ambang capaian mahasiswa (0-100)", d["nilai"]["ambang"]),
                                ("Target: % mahasiswa yang mencapai ambang", d["nilai"]["target_persen"])], 3):
        tulis(ws, r, 1, k, kepala=True, rata="left")
        tulis(ws, r, 2, v, isian=True)
    tulis(ws, 5, 1, "Sumber ketentuan", kepala=True, rata="left")
    tulis(ws, 5, 2, d["nilai"].get("sumber") or "CONTOH, ganti dengan ketentuan prodi atau kampus")
    tulis(ws, 7, 1, "Skor minimal", kepala=True)
    tulis(ws, 7, 2, "Huruf", kepala=True)
    huruf = sorted(d["nilai"]["huruf"], key=lambda x: x[1])
    for r, (h, b) in enumerate(huruf, 8):
        tulis(ws, r, 1, b, isian=True)
        tulis(ws, r, 2, h, isian=True)
    akhir_huruf = 7 + len(huruf)
    for i, t in enumerate(["Cara pakai:", "1. Isi nilai 0-100 di lembar Nilai, sel kuning saja.",
                           "2. Tugas yang tidak dikumpulkan diisi 0. Sel kosong berarti belum dinilai, jadi nilai akhirnya belum keluar.",
                           "3. Lembar Capaian dan Ringkasan terhitung sendiri. Bobot diatur di mk.json, bukan di sini.",
                           "4. CPL di sini hanya menggambarkan mata kuliah ini. CPL lulusan dihitung dari semua mata kuliah."], akhir_huruf + 2):
        ws.cell(i, 1, t)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 44, 40

    # Nilai
    ws = wb.create_sheet("Nilai")
    ws["A1"], ws["A1"].font = "Nilai mentah per asesmen dan Sub-CPMK", Font(bold=True, size=13)
    for r, t in ((3, "Asesmen"), (4, "Sub-CPMK"), (5, "CPMK"), (6, "Bobot (%)")):
        for k in (1, 2, 3):
            tulis(ws, r, k, {1: "No", 2: "NIM", 3: "Nama"}[k] if r == 6 else (t if k == 3 else None), kepala=True)
    ws["C6"] = "Nama / Bobot (%)"
    for i, (a, s, b) in enumerate(kol, 4):
        for r, v in ((3, a), (4, s), (5, sub[s]["cpmk"]), (6, b)):
            tulis(ws, r, i, v, kepala=True)
        ws.column_dimensions[L(i)].width = 11
    a1, a2 = L(4), L(3 + len(kol))
    kakhir, khuruf = 4 + len(kol), 5 + len(kol)
    for r in (3, 4, 5, 6):
        tulis(ws, r, kakhir, "Nilai akhir" if r == 6 else None, kepala=True)
        tulis(ws, r, khuruf, "Huruf" if r == 6 else None, kepala=True)
    kosong = set()
    for i in range(n):
        r, m = AWAL + i, mahasiswa[i] if i < len(mahasiswa) else {}
        tulis(ws, r, 1, i + 1)
        tulis(ws, r, 2, m.get("NIM"), isian=True, fmt="@")
        tulis(ws, r, 3, m.get("Nama"), isian=True, rata="left")
        for k, (a, s, _) in enumerate(kol, 4):
            tulis(ws, r, k, ambil_nilai(m, a, s, kosong) if m else None, isian=True)
        rg = f"{a1}{r}:{a2}{r}"
        tulis(ws, r, kakhir, f'=IF(COUNT({rg})={len(kol)},SUMPRODUCT({rg},${a1}$6:${a2}$6)/SUM(${a1}$6:${a2}$6),"")', fmt="0.00")
        tulis(ws, r, khuruf, f'=IF({L(kakhir)}{r}="","",LOOKUP(ROUND({L(kakhir)}{r},2),Pengaturan!$A$8:$A${akhir_huruf},Pengaturan!$B$8:$B${akhir_huruf}))')
    dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="100", allow_blank=True, showErrorMessage=True,
                        errorTitle="Nilai", error="Isi angka 0 sampai 100")
    dv.add(f"{a1}{AWAL}:{a2}{akhir}")
    ws.add_data_validation(dv)
    ws.freeze_panes = f"D{AWAL}"
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width, ws.column_dimensions["C"].width = 5, 16, 30

    # Capaian
    ukuran = [("Sub-CPMK", s, [s]) for s in sub]
    ukuran += [("CPMK", c, [s for s in sub if sub[s]["cpmk"] == c]) for c in cpmk]
    ukuran += [("CPL", c["kode"], [s for s in sub if obe.bagian_cpl(d, c["kode"], s)]) for c in d["cpl"]]
    wc = wb.create_sheet("Capaian")
    wc["A1"], wc["A1"].font = "Ketercapaian tiap mahasiswa (rata-rata berbobot, 0-100)", Font(bold=True, size=13)
    for k, t in ((1, "NIM"), (2, "Nama")):
        tulis(wc, 5, k, None, kepala=True)
        tulis(wc, 6, k, t, kepala=True)
    for k, (jenis, kode, anak) in enumerate(ukuran, 3):
        tulis(wc, 5, k, jenis, kepala=True)
        tulis(wc, 6, k, kode, kepala=True)
        wc.column_dimensions[L(k)].width = 11
        sel = [L(j) for j, (_, s, _) in enumerate(kol, 4) if s in anak]
        # Untuk CPL, bobot dikalikan porsi Sub-CPMK yang dibagikan ke CPL itu
        porsi = {L(j): f"*{round(obe.bagian_cpl(d, kode, s), 6)}" if jenis == "CPL" else "" for j, (_, s, _) in enumerate(kol, 4) if s in anak}
        for r in range(AWAL, akhir + 1):
            if not sel:
                tulis(wc, r, k, None)
                continue
            hitung = ",".join(f"Nilai!{x}{r}" for x in sel)
            atas = "+".join(f"Nilai!{x}{r}*Nilai!{x}$6{porsi[x]}" for x in sel)
            bawah = "+".join(f"Nilai!{x}$6{porsi[x]}" for x in sel)
            tulis(wc, r, k, f'=IF(COUNT({hitung})={len(sel)},({atas})/({bawah}),"")', fmt="0.0")
    for r in range(AWAL, akhir + 1):
        tulis(wc, r, 1, f'=IF(Nilai!B{r}="","",Nilai!B{r})')
        tulis(wc, r, 2, f'=IF(Nilai!C{r}="","",Nilai!C{r})', rata="left")
    area = f"C{AWAL}:{L(2 + len(ukuran))}{akhir}"
    wc.conditional_formatting.add(area, FormulaRule(formula=[f'AND(ISNUMBER(C{AWAL}),C{AWAL}<Pengaturan!$B$3)'], fill=MERAH))
    wc.freeze_panes = f"C{AWAL}"
    wc.column_dimensions["A"].width, wc.column_dimensions["B"].width = 16, 30

    # Ringkasan
    wr = wb.create_sheet("Ringkasan")
    wr["A1"], wr["A1"].font = "Ringkasan ketercapaian kelas", Font(bold=True, size=13)
    for k, t in enumerate(["Jenis", "Kode", "Uraian", "Bobot (%)", "Dinilai", "Rata-rata", "Mencapai ambang", "% mencapai", "Status"], 1):
        tulis(wr, 3, k, t, kepala=True)
    uraian = {x["kode"]: x["teks"] for x in d["cpl"] + d["cpmk"] + d["sub"]}
    bobot = {**obe.bobot_cpl(d), **obe.bobot_cpmk(d), **obe.bobot_sub(d)}
    for i, (jenis, kode, _) in enumerate(ukuran):
        r, rg = 4 + i, f"Capaian!{L(3 + i)}${AWAL}:{L(3 + i)}${akhir}"
        wr.row_dimensions[r].height = 30
        tulis(wr, r, 1, jenis)
        tulis(wr, r, 2, kode)
        tulis(wr, r, 3, uraian[kode], rata="left")
        tulis(wr, r, 4, bobot.get(kode, 0))
        tulis(wr, r, 5, f"=COUNT({rg})")
        tulis(wr, r, 6, f'=IF(E{r}=0,"",AVERAGE({rg}))', fmt="0.0")
        tulis(wr, r, 7, f'=COUNTIF({rg},">="&Pengaturan!$B$3)')
        tulis(wr, r, 8, f'=IF(E{r}=0,"",G{r}/E{r}*100)', fmt="0.0")
        tulis(wr, r, 9, f'=IF(E{r}=0,"Belum dinilai",IF(H{r}>=Pengaturan!$B$4,"Tercapai","Belum tercapai"))')
    wr.conditional_formatting.add(f"I4:I{3 + len(ukuran)}", FormulaRule(formula=['I4="Belum tercapai"'], fill=MERAH))
    for k, w in zip("ABCDEFGHI", (11, 13, 60, 10, 9, 11, 12, 12, 16)):
        wr.column_dimensions[k].width = w
    g = BarChart()
    g.type, g.title, g.legend = "bar", "Persentase mahasiswa yang mencapai ambang", None
    awal_c = 4 + len(sub)
    g.add_data(Reference(wr, min_col=8, min_row=awal_c, max_row=3 + len(ukuran)))
    g.set_categories(Reference(wr, min_col=2, min_row=awal_c, max_row=3 + len(ukuran)))
    g.y_axis.scaling.min, g.y_axis.scaling.max = 0, 100
    g.x_axis.scaling.orientation = "maxMin"
    g.x_axis.delete = g.y_axis.delete = False
    g.height, g.width = 9, 18
    wr.add_chart(g, f"B{6 + len(ukuran)}")
    for x in (wb["Nilai"], wc, wr):
        x.page_setup.orientation, x.page_setup.fitToWidth, x.page_setup.fitToHeight = "landscape", 1, 0
        x.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(keluar)
    return kosong


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mk")
    p.add_argument("--nilai", help="CSV dengan kolom NIM, Nama, dan boleh kolom nilai bernama 'T1:Sub-1' atau 'T1'")
    p.add_argument("--keluar", default="07-Buku-Nilai.xlsx")
    p.add_argument("--baris", type=int, default=40, help="jumlah baris kosong bila tanpa CSV")
    a = p.parse_args()
    d = obe.muat(a.mk)
    if any(x[0] == "SALAH" for x in obe.periksa(d)):
        raise SystemExit("mk.json masih ada yang SALAH; jalankan periksa.py")
    mhs = baca_csv(a.nilai) if a.nilai else []
    if mhs and "NIM" not in mhs[0]:
        raise SystemExit("CSV harus punya kolom NIM. Kolom yang terbaca: " + ", ".join(mhs[0]))
    kosong = buat(d, mhs, a.keluar, a.baris)
    print(f"Dibuat: {a.keluar} ({len(mhs)} mahasiswa)")
    if mhs:
        dikenal = {"NIM", "Nama"} | {x for a_, s, _ in obe.kolom_nilai(d) for x in (a_, f"{a_}:{s}")}
        asing = [k for k in mhs[0] if k not in dikenal]
        if asing:
            print("PERHATIAN kolom CSV tidak dipakai:", ", ".join(map(str, asing)))
        if kosong:
            print("PERHATIAN kolom nilai belum ada di CSV:", ", ".join(sorted(kosong)))
        gabung = [x["kode"] for x in d["asesmen"] if x["kode"] in mhs[0] and sum(1 for b in x["bobot"].values() if b) > 1]
        if gabung:
            print("PERHATIAN satu nilai dipakai untuk beberapa Sub-CPMK:", ", ".join(gabung), "sehingga capaian antar-Sub-CPMK tidak bisa dibedakan dari asesmen itu")
