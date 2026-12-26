#!/usr/bin/env python3
"""Membaca buku nilai yang sudah diisi, lalu membuat portofolio mata kuliah dan hasil.json.

hasil.json hanya berisi angka kelas, tanpa nama dan NIM, untuk direkap di tingkat prodi.
"""
import argparse
import json
import os
from collections import Counter

from openpyxl import load_workbook

import latex
import obe
import word
from obe import angka

STATUS = {True: "Tercapai", False: "Belum tercapai"}


def baca(d, path):
    ws = load_workbook(path)["Nilai"]
    kol = obe.kolom_nilai(d)
    nyata = [(ws.cell(3, k).value, ws.cell(4, k).value) for k in range(4, 4 + len(kol))]
    if nyata != [(a, s) for a, s, _ in kol]:
        raise SystemExit("Kolom buku nilai tidak sama dengan mk.json. Buat ulang buku nilai, atau pakai mk.json yang lama.")
    for k, (a, s, b) in enumerate(kol, 4):
        if ws.cell(6, k).value != b:
            raise SystemExit(f"Bobot {a}:{s} di buku nilai berbeda dengan mk.json")
    orang = []
    for r in range(7, ws.max_row + 1):
        v = [ws.cell(r, k).value for k in range(4, 4 + len(kol))]
        if ws.cell(r, 2).value in (None, "") and all(x is None for x in v):
            continue
        for x in v:
            if x is not None and (not isinstance(x, (int, float)) or not 0 <= x <= 100):
                raise SystemExit(f"Baris {r}: nilai {x!r} bukan angka 0-100")
        orang.append(v)
    return kol, orang


def atur(wb_path, d):
    """Ambang, target, dan huruf mengikuti lembar Pengaturan karena dosen bisa mengubahnya di sana."""
    ws = load_workbook(wb_path)["Pengaturan"]
    huruf, r = [], 8
    while isinstance(ws.cell(r, 1).value, (int, float)):
        huruf.append((ws.cell(r, 2).value, ws.cell(r, 1).value))
        r += 1
    return ws["B3"].value, ws["B4"].value, sorted(huruf, key=lambda x: -x[1])


def hitung(d, kol, orang, ambang, target, huruf):
    sub, cpmk = obe.per_kode(d["sub"]), obe.per_kode(d["cpmk"])
    anak = {("Sub-CPMK", s): {s} for s in sub}
    anak.update({("CPMK", c): {s for s in sub if sub[s]["cpmk"] == c} for c in cpmk})
    anak.update({("CPL", c["kode"]): {s for s in sub if obe.bagian_cpl(d, c["kode"], s)} for c in d["cpl"]})

    def rata(v, pilih, cpl=None):
        ada = [(x, b * (obe.bagian_cpl(d, cpl, s) if cpl else 1)) for x, (_, s, b) in zip(v, kol) if s in pilih]
        return None if not ada or any(x is None for x, _ in ada) else sum(x * b for x, b in ada) / sum(b for _, b in ada)

    hasil = []
    for (jenis, kode), pilih in anak.items():
        x = [y for v in orang if (y := rata(v, pilih, kode if jenis == "CPL" else None)) is not None]
        capai = sum(y >= ambang - 1e-9 for y in x)
        hasil.append({"jenis": jenis, "kode": kode, "dinilai": len(x), "rata": sum(x) / len(x) if x else None, "capai": capai,
                      "persen": capai / len(x) * 100 if x else None, "tercapai": capai / len(x) * 100 >= target if x else None})
    akhir = [y for v in orang if (y := rata(v, set(sub))) is not None]
    sebar = Counter(next(h for h, b in huruf if round(y, 2) >= b) for y in akhir)
    butir = []
    for k, (a, s, b) in enumerate(kol):
        x = [v[k] for v in orang if v[k] is not None]
        butir.append({"asesmen": a, "sub": s, "bobot": b, "rata": sum(x) / len(x) if x else None, "nol": sum(y == 0 for y in x)})
    return hasil, akhir, [(h, sebar[h]) for h, _ in huruf], butir


def f1(x):
    return "-" if x is None else f"{x:.1f}".replace(".", ",")


def dokumen(d, h, akhir, sebar, butir, ambang, target, ev, jumlah):
    mk = d["mk"]
    doc = word.dokumen(f"Portofolio {mk.get('nama', '')}")
    word.judul(doc, "PORTOFOLIO MATA KULIAH", mk.get("nama", ""), f"Tahun akademik {mk.get('tahun_akademik', '')}")
    word.tabel_isian(doc, [("Kode / sks", f"{mk.get('kode')} / {angka(sum(obe.sks(d)))}"), ("Dosen pengampu", obe.daftar(mk.get("pengampu"))),
                           ("Mahasiswa", f"{jumlah} terdaftar, {len(akhir)} nilainya lengkap"),
                           ("Ukuran capaian", f"Tercapai bila sedikitnya {angka(target)}% mahasiswa memperoleh {angka(ambang)} atau lebih"),
                           ("Sumber ukuran", d["nilai"].get("sumber") or "CONTOH, belum dicocokkan dengan ketentuan prodi")])
    teks = {x["kode"]: x["teks"] for x in d["cpl"] + d["cpmk"] + d["sub"]}
    for jenis, jdl in (("CPL", "Ketercapaian CPL pada mata kuliah ini"), ("CPMK", "Ketercapaian CPMK"), ("Sub-CPMK", "Ketercapaian Sub-CPMK")):
        doc.add_heading(jdl, 2)
        word.tabel_data(doc, ["Kode", "Uraian", "Rata-rata", "Mencapai", "%", "Status"],
                        [[x["kode"], teks[x["kode"]], f1(x["rata"]), f"{x['capai']}/{x['dinilai']}", f1(x["persen"]), STATUS.get(x["tercapai"], "Belum dinilai")]
                         for x in h if x["jenis"] == jenis], [2, 7.5, 1.7, 1.8, 1.3, 2.3], ukuran=8.5, tengah=(2, 3, 4, 5))
    doc.add_paragraph("CPL di atas hanya menggambarkan sumbangan mata kuliah ini, bukan ketercapaian CPL lulusan.")
    doc.add_heading("Sebaran nilai akhir", 2)
    word.tabel_data(doc, ["Huruf"] + [x[0] for x in sebar], [["Mahasiswa"] + [x[1] for x in sebar]], [2.5] + [1.3] * len(sebar), tengah=range(1, len(sebar) + 1))
    doc.add_heading("Hasil per asesmen", 2)
    word.tabel_data(doc, ["Asesmen", "Sub-CPMK", "Bobot (%)", "Rata-rata", "Bernilai 0"], [[b["asesmen"], b["sub"], angka(b["bobot"]), f1(b["rata"]), b["nol"]] for b in butir],
                    [3, 3, 2, 2, 2], tengah=(1, 2, 3, 4))
    doc.add_heading("Analisis dosen", 2)
    analisis = ev.get("analisis", {})
    lemah = [x["kode"] for x in h if x["jenis"] != "CPL" and x["tercapai"] is False]
    if not lemah and not analisis:
        doc.add_paragraph("Semua CPMK dan Sub-CPMK mencapai target.")
    for kode in list(dict.fromkeys(lemah + list(analisis))):
        doc.add_paragraph(f"{kode}: {analisis.get(kode) or '(penyebab diisi dosen)'}", style="List Bullet")
    doc.add_heading("Hasil tindak lanjut semester lalu", 2)
    doc.add_paragraph(ev.get("tindak_lanjut_lalu") or "(diisi dosen; tulis 'belum ada' bila ini pengukuran pertama)")
    doc.add_heading("Rencana perbaikan semester berikutnya", 2)
    tl = ev.get("tindak_lanjut") or [{"masalah": k} for k in lemah] or [{}]
    word.tabel_data(doc, ["Masalah", "Tindakan", "Bukti keberhasilan", "Penanggung jawab", "Waktu"],
                    [[x.get(k, "") for k in ("masalah", "tindakan", "bukti", "pj", "waktu")] for x in tl], [3.5, 5, 3.5, 2.5, 2])
    doc.add_heading("Lampiran yang perlu disertakan", 2)
    for x in ("RPS dan kontrak kuliah yang disahkan", "Soal, kisi-kisi, rencana tugas, dan rubrik", "Contoh pekerjaan mahasiswa bernilai tinggi, sedang, dan rendah",
              "Jurnal perkuliahan dan rekap kehadiran", "Buku nilai", "Hasil umpan balik mahasiswa"):
        doc.add_paragraph("☐ " + x)
    word.tanda_tangan(doc, [("Ketua Program Studi,", mk.get("kaprodi")), ("Dosen pengampu,", (obe.daftar(mk.get("pengampu")) or [""])[0])])
    return doc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mk")
    p.add_argument("buku", help="buku nilai yang sudah diisi")
    p.add_argument("--evaluasi", help="evaluasi.json berisi analisis dan tindak lanjut dari dosen")
    p.add_argument("--keluar", default="08-Portofolio.pdf")
    p.add_argument("--word", action="store_true", help="buat juga berkas Word untuk disunting")
    p.add_argument("--hasil", default="hasil.json")
    a = p.parse_args()
    d = obe.muat(a.mk)
    kol, orang = baca(d, a.buku)
    if not orang:
        raise SystemExit("Belum ada nilai di buku nilai")
    ambang, target, huruf = atur(a.buku, d)
    h, akhir, sebar, butir = hitung(d, kol, orang, ambang, target, huruf)
    ev = json.load(open(a.evaluasi, encoding="utf-8")) if a.evaluasi else {}
    dasar, akhiran = os.path.splitext(a.keluar)
    latex.simpan(dokumen(d, h, akhir, sebar, butir, ambang, target, ev, len(orang)), dasar, a.word or akhiran == ".docx")
    bobot = obe.bobot_cpl(d)
    with open(a.hasil, "w", encoding="utf-8") as f:
        json.dump({"mk": d["mk"].get("nama"), "kode": d["mk"].get("kode"), "sks": sum(obe.sks(d)), "tahun_akademik": d["mk"].get("tahun_akademik"),
                   "ambang": ambang, "target_persen": target, "mahasiswa": len(orang),
                   "cpl": [{**{k: x[k] for k in ("kode", "dinilai", "rata", "capai", "persen")}, "teks": obe.per_kode(d["cpl"])[x["kode"]]["teks"], "bobot": bobot[x["kode"]]}
                           for x in h if x["jenis"] == "CPL"]}, f, ensure_ascii=False, indent=2)
    for x in h:
        print(f"{x['jenis']:<9} {x['kode']:<10} rata {f1(x['rata']):>5}  {x['capai']}/{x['dinilai']} ({f1(x['persen'])}%)  {STATUS.get(x['tercapai'], 'Belum dinilai')}")
    kurang = len(orang) - len(akhir)
    if kurang:
        print(f"PERHATIAN {kurang} mahasiswa nilainya belum lengkap dan tidak dihitung di capaian yang datanya kosong")
    print("Dibuat:", a.hasil)
