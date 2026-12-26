#!/usr/bin/env python3
"""Membuat dokumen perangkat OBE dari mk.json: LaTeX, lalu PDF (Word bila diminta).

Keluaran: RPS, kontrak kuliah, rencana tugas, rubrik, kisi-kisi dan soal, jurnal perkuliahan.
"""
import argparse
import os
import sys

import latex
import obe
import word
from obe import angka, daftar

# Tabel mingguan RPS Model-1, Panduan Penyusunan Kurikulum Pendidikan Tinggi Edisi 5 (2024) hal. 119.
# Isi tiap kolom: (grup, judul, isi, lebar). Templat kampus diatur lewat "format": {"kolom": [...]}.
FORMAT = {
    "dikti": [
        ("", "Mg Ke-", "minggu", 1.2), ("", "Kemampuan akhir tiap tahapan belajar (Sub-CPMK)", "sub", 4),
        ("Penilaian", "Indikator", "indikator", 3.8), ("Penilaian", "Teknik & Kriteria", "kriteria", 3.4),
        ("Bentuk Pembelajaran; Metode Pembelajaran; Penugasan Mahasiswa; [Estimasi Waktu]", "Luring", "luring_tugas", 5),
        ("Bentuk Pembelajaran; Metode Pembelajaran; Penugasan Mahasiswa; [Estimasi Waktu]", "Daring", "daring", 2.8),
        ("", "Materi Pembelajaran [Pustaka]", "materi_pustaka", 4), ("", "Bobot Penilaian (%)", "bobot", 1.7)],
}
CATATAN = [
    "CPL-PRODI adalah kemampuan yang dimiliki setiap lulusan prodi: sikap, pengetahuan, dan keterampilan sesuai jenjangnya.",
    "CPL yang dibebankan pada mata kuliah adalah sebagian CPL-PRODI yang dipakai untuk membentuk mata kuliah ini.",
    "CPMK adalah jabaran khusus dari CPL yang dibebankan pada mata kuliah, sesuai bahan kajiannya.",
    "Sub-CPMK adalah kemampuan akhir yang terukur pada tiap tahapan belajar, sebagai jabaran CPMK.",
    "Indikator adalah pernyataan spesifik dan terukur tentang kinerja hasil belajar mahasiswa yang disertai bukti.",
    "Kriteria penilaian adalah tolok ukur ketercapaian berdasarkan indikator, agar penilaian konsisten dan tidak bias.",
    "Teknik penilaian: tes dan non-tes.",
    "Bobot penilaian adalah persentase penilaian tiap Sub-CPMK; jumlahnya 100%. Bobot dicantumkan pada minggu pertama Sub-CPMK itu diajarkan.",
]
PILIHAN = ("rps", "kontrak", "tugas", "rubrik", "kisi", "jurnal")


def kaki(d, nama):
    return f"{nama} {d['mk'].get('nama', '')} | {d['institusi'].get('prodi', '')}"


def daftar_pustaka(d):
    return d["pustaka"]["utama"] + d["pustaka"]["pendukung"]


def teks_sks(d):
    t, p = obe.sks(d)
    return f"{angka(t + p)} (T={angka(t)}, P={angka(p)})"


def waktu(d, n, jenis):
    """Estimasi waktu untuk n minggu, misalnya 2 x (3 x 50 menit)."""
    t, p = obe.sks(d)
    bagian = []
    if t:
        bagian.append(f"{n} x ({angka(t)} x {d['waktu'][jenis]} menit)")
    if p and jenis == "tatap_muka":
        bagian.append(f"praktik {n} x ({angka(p)} x {d['waktu']['praktik']} menit)")
    return " + ".join(bagian)


def teks_sub(s):
    return s["teks"] + (f" [{s['level']}]" if s.get("level") else "")


def mulai_sub(d, kode):
    return min(obe.minggu_list(m["minggu"])[0] for m in d["mingguan"] if not m.get("evaluasi") and kode in daftar(m.get("sub")))


def jumlah_minggu(d, kode):
    return sum(len(obe.minggu_list(m["minggu"])) for m in d["mingguan"] if not m.get("evaluasi") and kode in daftar(m.get("sub")))


def sel_mingguan(d, m, jenis):
    sub, cpmk = obe.per_kode(d["sub"]), obe.per_kode(d["cpmk"])
    minggu = obe.minggu_list(m["minggu"])
    n, kode = len(minggu), daftar(m.get("sub"))
    jatuh = [a for a in d["asesmen"] if a.get("minggu") and int(a["minggu"]) in minggu]
    if jenis == "minggu":
        return obe.teks_minggu(m["minggu"])
    if jenis == "sub":
        return [f"**{k}:** {teks_sub(sub[k])}" for k in kode]
    if jenis == "cpmk_sub":
        hasil = []
        for k in kode:
            c = cpmk[sub[k]["cpmk"]]
            hasil += [f"**{c['kode']}** ({', '.join(daftar(c['cpl']))})", f"**{k}:** {sub[k]['teks']}"]
        return hasil
    if jenis == "indikator":
        return daftar(m.get("indikator")) or [i for k in kode for i in daftar(sub[k].get("indikator"))]
    if jenis == "kriteria":
        h = [f"**{a['kode']}** (minggu {a['minggu']}): {a.get('teknik') or a.get('bentuk', '')}" for a in d["asesmen"] if any(a["bobot"].get(k) for k in kode)]
        return (["**Teknik:**"] + h if h else []) + ([f"**Kriteria:** {m['kriteria']}"] if m.get("kriteria") else [])
    if jenis == "kriteria_bobot":
        return [f"**{a['kode']}:** {a['nama']}, {a.get('teknik') or a.get('bentuk', '')} ({angka(obe.bobot_asesmen(a))}%)" for a in jatuh]
    if jenis in ("luring", "luring_tugas"):
        h = [f"**Bentuk:** {m['bentuk']}"] if m.get("bentuk") else []
        if m.get("metode"):
            h.append(f"**Metode:** {m['metode']}")
        h += daftar(m.get("luring"))
        if m.get("bentuk"):
            h.append(f"[PB: {waktu(d, n, 'tatap_muka')}]")
        if jenis == "luring_tugas":
            if m.get("mandiri"):
                h += [f"**Kegiatan mandiri:** {'; '.join(daftar(m['mandiri']))}", f"[KM: {waktu(d, n, 'mandiri')}]" if obe.sks(d)[0] else ""]
            if m.get("kolaboratif"):
                h += [f"**Penugasan:** {'; '.join(daftar(m['kolaboratif']))}", f"[PT: {waktu(d, n, 'terstruktur')}]" if obe.sks(d)[0] else ""]
        return h
    if jenis in ("mandiri", "kolaboratif"):
        h = daftar(m.get(jenis))
        return h + [f"[{waktu(d, n, 'mandiri' if jenis == 'mandiri' else 'terstruktur')}]"] if h and obe.sks(d)[0] else h
    if jenis == "bobot":
        baru = [k for k in kode if minggu[0] == mulai_sub(d, k)]
        return [f"{angka(obe.bobot_sub(d)[k])}%" if len(kode) == 1 else f"{k}: {angka(obe.bobot_sub(d)[k])}%" for k in baru]
    if jenis == "pustaka":
        return ", ".join(f"[{p}]" for p in daftar(m.get("pustaka")))
    if jenis == "materi_pustaka":
        p = sel_mingguan(d, m, "pustaka")
        return daftar(m.get("materi")) + ([p] if p else [])
    return daftar(m.get(jenis))


def tabel_mingguan(doc, d):
    f = d.get("format", "dikti")
    if isinstance(f, dict):
        kolom = [(k.get("grup", ""), k["judul"], k["isi"], k.get("lebar", 3)) for k in f["kolom"]]
    else:
        if f not in FORMAT:
            raise SystemExit(f"Format '{f}' tidak dikenal. Pakai \"dikti\" atau {{\"kolom\": [...]}} (lihat references/skema.md).")
        kolom = FORMAT[f]
    ada_grup = any(k[0] for k in kolom)
    awal = 3 if ada_grup else 2
    t = word.tabel(doc, awal + len(d["mingguan"]), len(kolom), [k[3] for k in kolom])
    for i, (grup, jdl, _, _) in enumerate(kolom):
        if ada_grup and not grup:
            word.isi(t.cell(0, i).merge(t.cell(1, i)), jdl, tebal=True, tengah=True, ukuran=8, latar=word.ABU)
        else:
            word.isi(t.cell(awal - 2, i), jdl, tebal=True, tengah=True, ukuran=8, latar=word.ABU)
        word.isi(t.cell(awal - 1, i), f"({i + 1})", tengah=True, ukuran=7.5, latar=word.ABU)
    i = 0
    while ada_grup and i < len(kolom):
        j = i
        while j + 1 < len(kolom) and kolom[j + 1][0] == kolom[i][0]:
            j += 1
        if kolom[i][0]:
            word.isi(t.cell(0, i).merge(t.cell(0, j)), kolom[i][0], tebal=True, tengah=True, ukuran=8, latar=word.ABU)
        i = j + 1
    for r in t.rows[:awal]:
        word.atur_baris(r, kepala=True)
    for baris, m in zip(t.rows[awal:], sorted(d["mingguan"], key=lambda x: obe.minggu_list(x["minggu"])[0])):
        word.atur_baris(baris)
        if m.get("evaluasi"):
            word.isi(baris.cells[0], obe.teks_minggu(m["minggu"]), tebal=True, tengah=True, ukuran=8, latar=word.ABU)
            word.isi(baris.cells[1].merge(baris.cells[-1]), f"**{m['evaluasi']}** ({', '.join(daftar(m.get('sub')))}): validasi hasil penilaian, evaluasi, dan perbaikan proses pembelajaran berikutnya",
                     ukuran=8, latar=word.ABU)
            continue
        for sel, (_, _, jenis, _) in zip(baris.cells, kolom):
            word.isi(sel, sel_mingguan(d, m, jenis), ukuran=8, tengah=jenis in ("minggu", "bobot", "pustaka"))


def matriks(doc, kepala, baris_kode, kolom_kode, nilai, jumlah=False):
    data = []
    for b in baris_kode:
        x = [nilai(b, k) for k in kolom_kode]
        data.append([b] + [angka(v) if isinstance(v, (int, float)) and v else (v or "") for v in x]
                    + ([angka(sum(v or 0 for v in x))] if jumlah else []))
    if jumlah:
        tot = [sum(nilai(b, k) or 0 for b in baris_kode) for k in kolom_kode]
        data.append(["Jumlah"] + [angka(v) for v in tot] + [angka(sum(tot))])
    k = [kepala] + list(kolom_kode) + (["Jumlah"] if jumlah else [])
    return word.tabel_data(doc, k, data, [2.4] + [1.5] * (len(k) - 1), ukuran=8.5, tengah=range(1, len(k)))


def korelasi(sel, d):
    """Tabel korelasi CPL terhadap Sub-CPMK beserta bobot dan jumlah minggunya."""
    bagi, bs, cpl = obe.bagi_cpl(d), obe.bobot_sub(d), [c["kode"] for c in d["cpl"]]
    f = lambda x: angka(x) if x else ""
    data = [["Sub-CPMK"] + [f"{c} (%)" for c in cpl] + ["Bobot penilaian (%)", "Jumlah minggu"]]
    data += [[k] + [f(bagi[k].get(c)) for c in cpl] + [angka(bs[k]), jumlah_minggu(d, k)] for k in bagi]
    data.append(["Jumlah"] + [f(obe.bobot_cpl(d)[c]) for c in cpl] + [angka(sum(bs.values())), ""])
    t = sel.add_table(len(data), len(data[0]))
    t.style = "Table Grid"
    for i, (baris, x) in enumerate(zip(t.rows, data)):
        for j, (c, v) in enumerate(zip(baris.cells, x)):
            word.isi(c, v, tebal=i in (0, len(data) - 1) or j == 0, tengah=j > 0, ukuran=8, latar=word.ABU if i == 0 else None)
    sel.add_paragraph().paragraph_format.space_after = word.Pt(0)


def kepala_rps(doc, d):
    """Bagian identitas RPS, mengikuti RPS Model-1 di panduan Dikti hal. 117-118."""
    ins, mk = d["institusi"], d["mk"]
    t_sks, p_sks = obe.sks(d)
    pu, pp = d["pustaka"]["utama"], d["pustaka"]["pendukung"]
    blok = [("CPL-PRODI yang dibebankan pada MK", [(c["kode"], c["teks"]) for c in d["cpl"]]),
            ("Capaian Pembelajaran Mata Kuliah (CPMK)", [(c["kode"], f"{c['teks']} ({', '.join(daftar(c['cpl']))})") for c in d["cpmk"]]),
            ("Kemampuan akhir tiap tahapan belajar (Sub-CPMK)", [(s["kode"], f"{teks_sub(s)} ({s['cpmk']})") for s in d["sub"]])]
    bawah = [("Deskripsi Singkat MK", mk.get("deskripsi")),
             ("Bahan Kajian: Materi pembelajaran", [f"{i}. {b}" for i, b in enumerate(daftar(d.get("bahan_kajian")), 1)]),
             ("Pustaka", ["**Utama:**"] + [f"[{i}] {p}" for i, p in enumerate(pu, 1)] + (["**Pendukung:**"] if pp else [])
              + [f"[{i}] {p}" for i, p in enumerate(pp, len(pu) + 1)]),
             ("Dosen Pengampu", daftar(mk.get("pengampu"))), ("Matakuliah syarat", mk.get("prasyarat") or "-")]
    awal_cp = 6
    akhir_cp = awal_cp + sum(1 + len(x) for _, x in blok) + 2
    t = word.tabel(doc, akhir_cp + len(bawah), 7, [3.6, 2.3, 6, 2.2, 2.2, 3, 3.6])
    for r in t.rows:
        word.atur_baris(r)
    gab = lambda r, a, b: t.cell(r, a).merge(t.cell(r, b))
    k = dict(tebal=True, tengah=True, ukuran=9, latar=word.ABU)
    if ins.get("logo"):
        p = t.cell(0, 0).paragraphs[0]
        p.alignment = word.TENGAH
        p.add_run().add_picture(ins["logo"], height=word.Cm(1.8))
    else:
        word.isi(t.cell(0, 0), "LOGO INSTITUSI", **k)
    word.isi(gab(0, 1, 5), [ins.get("perguruan_tinggi", "").upper(), ins.get("fakultas", "").upper(), f"PROGRAM STUDI {ins.get('prodi', '')} {ins.get('jenjang', '')}".strip().upper()], **k)
    word.isi(t.cell(0, 6), ["Kode Dokumen", mk.get("kode_dokumen", "")], **k)
    word.isi(gab(1, 0, 6), "RENCANA PEMBELAJARAN SEMESTER", **k)
    for a, b, x in ((0, 0, "MATA KULIAH (MK)"), (1, 1, "KODE"), (2, 2, "Rumpun MK"), (3, 4, "BOBOT (sks)"), (5, 5, "SEMESTER"), (6, 6, "Tgl Penyusunan")):
        word.isi(gab(2, a, b), x, **k)
    for i, x in enumerate((mk.get("nama"), mk.get("kode"), mk.get("rumpun"), f"T={angka(t_sks)}", f"P={angka(p_sks)}", mk.get("semester"), mk.get("tanggal"))):
        word.isi(t.cell(3, i), x, tengah=True, ukuran=9)
    word.isi(t.cell(4, 0).merge(t.cell(5, 0)), "OTORISASI / PENGESAHAN", tebal=True, ukuran=9)
    for a, b, x, y in ((1, 2, "Dosen Pengembang RPS", "pengembang"), (3, 4, "Koordinator RMK", "koordinator"), (5, 6, "Ka PRODI", "kaprodi")):
        word.isi(gab(4, a, b), x, **k)
        word.isi(gab(5, a, b), [" ", " ", " ", mk.get(y) or "(tanda tangan dan nama)"], tengah=True, ukuran=9)
    r = awal_cp
    for jdl, isi_blok in blok:
        word.isi(gab(r, 1, 6), jdl, tebal=True, ukuran=9, latar=word.ABU)
        for i, (kode, teks) in enumerate(isi_blok, r + 1):
            word.isi(t.cell(i, 1), kode, tebal=True, ukuran=9)
            word.isi(gab(i, 2, 6), teks, ukuran=9)
        r += 1 + len(isi_blok)
    word.isi(gab(r, 1, 6), "Korelasi CPL terhadap Sub-CPMK", tebal=True, ukuran=9, latar=word.ABU)
    korelasi(gab(r + 1, 1, 6), d)
    word.isi(t.cell(awal_cp, 0).merge(t.cell(akhir_cp - 1, 0)), "Capaian Pembelajaran", tebal=True, ukuran=9)
    for i, (jdl, x) in enumerate(bawah, akhir_cp):
        word.isi(t.cell(i, 0), jdl, tebal=True, ukuran=9)
        word.isi(gab(i, 1, 6), x, ukuran=9)
    if d.get("sumber_cpl"):
        doc.add_paragraph(f"Sumber CPL: {d['sumber_cpl']}").runs[0].font.size = word.Pt(8)


def rps(d):
    doc = word.dokumen(kaki(d, "RPS"), lanskap=True, ukuran=9)
    kepala_rps(doc, d)
    doc.add_heading("Rencana Pembelajaran Mingguan", 2).paragraph_format.page_break_before = True
    tabel_mingguan(doc, d)
    w = d["waktu"]
    catatan = CATATAN + [f"PB: proses belajar terbimbing {w['tatap_muka']} menit; PT: penugasan terstruktur {w['terstruktur']} menit; KM: kegiatan mandiri {w['mandiri']} menit, "
                         "per sks per minggu. Satu sks setara 45 jam per semester (Permendiktisaintek 39/2025 Pasal 15 ayat 6)."]
    doc.add_heading("Catatan", 3)
    for i, x in enumerate(catatan, 1):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = word.Pt(1)
        p.add_run(f"{i}. {x}").font.size = word.Pt(8)
    doc.add_heading("Rencana Asesmen", 2).paragraph_format.page_break_before = True
    ases = obe.per_kode(d["asesmen"])
    word.tabel_data(doc, ["Kode", "Asesmen", "Bentuk", "Teknik dan instrumen", "Minggu", "Bobot (%)"],
                    [[a["kode"], a["nama"], a.get("bentuk"), a.get("teknik"), a.get("minggu"), angka(obe.bobot_asesmen(a))] for a in d["asesmen"]],
                    [1.5, 7, 3, 6, 1.6, 1.8], tengah=(4, 5))
    doc.add_heading("Sebaran bobot asesmen per Sub-CPMK (%)", 3)
    matriks(doc, "Asesmen", list(ases), [s["kode"] for s in d["sub"]], lambda a, s: ases[a]["bobot"].get(s, 0), jumlah=True)
    return doc


def kontrak(d):
    ins, mk = d["institusi"], d["mk"]
    doc = word.dokumen(kaki(d, "Kontrak Kuliah"))
    word.judul(doc, "KONTRAK PERKULIAHAN", mk.get("nama", ""), f"{ins.get('prodi', '')}, {ins.get('perguruan_tinggi', '')}")
    word.tabel_isian(doc, [("Kode / sks", f"{mk.get('kode', '')} / {teks_sks(d)}"), ("Semester", f"{mk.get('semester', '')} ({mk.get('tahun_akademik', '')})"),
                           ("Dosen pengampu", daftar(mk.get("pengampu"))), ("Laman kuliah", mk.get("lms") or "-")])
    doc.add_heading("Manfaat dan deskripsi", 2)
    doc.add_paragraph(mk.get("deskripsi", ""))
    doc.add_heading("Yang akan Anda kuasai", 2)
    for c in d["cpmk"]:
        doc.add_paragraph(f"{c['kode']}: {c['teks']}", style="List Bullet")
    doc.add_heading("Komponen nilai", 2)
    word.tabel_data(doc, ["Asesmen", "Minggu", "Bobot (%)", "Sub-CPMK yang dinilai"],
                    [[a["nama"], a.get("minggu"), angka(obe.bobot_asesmen(a)), ", ".join(k for k, b in a["bobot"].items() if b)] for a in d["asesmen"]],
                    [6, 1.7, 2, 6], tengah=(1, 2))
    h = sorted(d["nilai"]["huruf"], key=lambda x: -x[1])
    word.tabel_data(doc, ["Nilai huruf"] + [x[0] for x in h], [["Skor minimal"] + [angka(x[1]) for x in h]], [3] + [1.5] * len(h), tengah=range(1, len(h) + 1))
    doc.add_paragraph("Sumber batas nilai: " + (d["nilai"].get("sumber") or "CONTOH, belum dicocokkan dengan pedoman akademik kampus."))
    doc.add_heading("Aturan yang disepakati", 2)
    aturan = daftar(d.get("aturan")) or ["(diisi bersama mahasiswa pada pertemuan pertama)"] * 4
    for x in aturan:
        doc.add_paragraph(x, style="List Number")
    doc.add_heading("Jadwal ringkas", 2)
    word.tabel_data(doc, ["Minggu", "Pokok bahasan", "Tagihan"],
                    [[obe.teks_minggu(m["minggu"]), m.get("evaluasi") or "; ".join(daftar(m.get("materi"))),
                      "; ".join(a["nama"] for a in d["asesmen"] if a.get("minggu") and int(a["minggu"]) in obe.minggu_list(m["minggu"]))] for m in d["mingguan"]],
                    [1.5, 9, 5], tengah=(0,))
    word.tanda_tangan(doc, [("Perwakilan mahasiswa,", ""), ("Dosen pengampu,", (daftar(mk.get("pengampu")) or [""])[0])])
    return doc


def tabel_rubrik(doc, r):
    skala = [f"{s['nama']} ({s['rentang']})" for s in r["skala"]]
    word.tabel_data(doc, ["Kriteria", "Bobot (%)"] + skala,
                    [[[f"**{k['nama']}**", k.get("sub", "")], angka(k["bobot"])] + k["deskriptor"] for k in r["kriteria"]],
                    [3, 1.4] + [3.6] * len(skala), ukuran=8, tengah=(1,))


def tugas(d):
    doc = word.dokumen(kaki(d, "Rencana Tugas Mahasiswa"))
    ases, rub, sub, mk = obe.per_kode(d["asesmen"]), obe.per_kode(d["rubrik"]), obe.per_kode(d["sub"]), d["mk"]
    for i, x in enumerate(d["tugas"]):
        if i:
            doc.add_page_break()
        a = ases[x["asesmen"]]
        word.judul(doc, "RENCANA TUGAS MAHASISWA", d["institusi"].get("prodi", ""))
        kode_sub = [k for k, b in a["bobot"].items() if b]
        baris = [
            ("MATA KULIAH", f"{mk.get('nama')} ({mk.get('kode')}), {teks_sks(d)} sks, semester {mk.get('semester')}"),
            ("DOSEN PENGAMPU", daftar(mk.get("pengampu"))), ("METODE PENUGASAN", x.get("metode_penugasan") or a.get("bentuk")), ("JUDUL TUGAS", x["judul"]),
            ("SUB CAPAIAN PEMBELAJARAN MATA KULIAH", [f"**{k}:** {teks_sub(sub[k])}" for k in kode_sub]), ("DESKRIPSI TUGAS", x.get("deskripsi")),
            ("LANGKAH PENGERJAAN TUGAS", [f"{n}. {l}" for n, l in enumerate(daftar(x.get("metode")), 1)]),
            ("BENTUK DAN FORMAT LUARAN", x.get("luaran")),
            ("INDIKATOR, KRITERIA, DAN BOBOT PENILAIAN", [f"Bobot {angka(obe.bobot_asesmen(a))}% dari nilai akhir (" + ", ".join(f"{k} {angka(a['bobot'][k])}%" for k in kode_sub) + ")"]
             + ([f"Rubrik {x['rubrik']} di bawah"] if x.get("rubrik") else [])),
            ("JADWAL PELAKSANAAN", x.get("jadwal") or f"Dikumpulkan minggu ke-{a.get('minggu')}"),
            ("LAIN-LAIN", daftar(x.get("lain")) + ([f"Pemakaian AI: {x['aturan_ai']}"] if x.get("aturan_ai") else [])),
            ("DAFTAR RUJUKAN", [f"[{p}] {daftar_pustaka(d)[int(p) - 1]}" for p in daftar(x.get("rujukan"))])]
        word.tabel_isian(doc, [b for b in baris if b[1]])
        if x.get("rubrik"):
            doc.add_heading(f"Rubrik {x['rubrik']}: {rub[x['rubrik']]['nama']}", 3)
            tabel_rubrik(doc, rub[x["rubrik"]])
    return doc


def rubrik(d):
    """Lembar penilaian siap pakai: deskriptor lengkap ditambah kolom skor."""
    doc = word.dokumen(kaki(d, "Rubrik"), lanskap=True)
    for i, r in enumerate(d["rubrik"]):
        if i:
            doc.add_page_break()
        word.judul(doc, f"RUBRIK PENILAIAN {r['kode']}", r["nama"])
        word.tabel_isian(doc, [("Asesmen", ", ".join(daftar(r.get("asesmen")))), ("Nama / NIM / kelompok", "")], lebar=(1, 4))
        tabel_rubrik(doc, r)
        word.tabel_data(doc, ["Kriteria", "Bobot (%)", "Skor (0-100)", "Bobot x Skor / 100", "Catatan"],
                        [[k["nama"], angka(k["bobot"]), "", "", ""] for k in r["kriteria"]] + [["Nilai", "100", "", "", ""]],
                        [5, 2, 2.5, 3, 8], tengah=(1,))
    return doc


def kisi(d):
    doc = word.dokumen(kaki(d, "Kisi-kisi dan Soal"), lanskap=True)
    ases = obe.per_kode(d["asesmen"])
    for i, u in enumerate(d["kisi"]):
        a = ases[u["asesmen"]]
        if i:
            doc.add_page_break()
        word.judul(doc, f"KISI-KISI {a['nama'].upper()}", d["mk"].get("nama", ""))
        word.tabel_data(doc, ["No", "Sub-CPMK", "Indikator soal", "Level", "Bentuk", "Skor"],
                        [[b["no"], b["sub"], b.get("indikator"), b.get("level"), b.get("bentuk"), angka(b["skor"])] for b in u["butir"]],
                        [1, 2.2, 13, 1.5, 3, 1.5], tengah=(0, 1, 3, 5))
        doc.add_page_break()
        word.judul(doc, a["nama"].upper(), f"{d['mk'].get('nama', '')} | {d['mk'].get('tahun_akademik', '')}")
        doc.add_paragraph(f"Waktu: {u.get('durasi', '........')}     Sifat: {u.get('sifat', '........')}     Nama/NIM: ................................")
        for b in u["butir"]:
            doc.add_paragraph(f"{b['no']}. ({b['sub']}, skor {angka(b['skor'])}) {b.get('soal') or '(soal belum ditulis)'}")
        doc.add_page_break()
        word.judul(doc, "PEDOMAN PENSKORAN (RAHASIA, UNTUK DOSEN)", a["nama"])
        word.tabel_data(doc, ["No", "Pokok jawaban dan pembagian skor", "Skor"], [[b["no"], b.get("kunci") or "(belum ditulis)", angka(b["skor"])] for b in u["butir"]],
                        [1, 18, 1.5], tengah=(0, 2))
    return doc


def jurnal(d):
    doc = word.dokumen(kaki(d, "Jurnal Perkuliahan"), lanskap=True)
    word.judul(doc, "JURNAL PERKULIAHAN", d["mk"].get("nama", ""), f"Tahun akademik {d['mk'].get('tahun_akademik', '')}")
    data = []
    for m in d["mingguan"]:
        for n in obe.minggu_list(m["minggu"]):
            data.append([n, m.get("evaluasi") or "; ".join(daftar(m.get("materi"))), ", ".join(daftar(m.get("sub"))), "", "", "", "", ""])
    word.tabel_data(doc, ["Mg", "Rencana materi", "Sub-CPMK", "Tanggal", "Realisasi materi", "Hadir", "Kendala dan catatan", "Paraf"],
                    data, [1, 7, 2.3, 2, 5, 1.3, 5, 1.5], tengah=(0, 2))
    return doc


NAMA = {"rps": "01-RPS", "kontrak": "02-Kontrak-Kuliah", "tugas": "03-Rencana-Tugas", "rubrik": "04-Rubrik", "kisi": "05-Kisi-kisi-dan-Soal", "jurnal": "06-Jurnal-Perkuliahan"}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mk")
    p.add_argument("--keluar", default="perangkat", help="folder keluaran")
    p.add_argument("--jenis", nargs="+", choices=PILIHAN, default=PILIHAN)
    p.add_argument("--word", action="store_true", help="buat juga berkas Word untuk disunting")
    p.add_argument("--paksa", action="store_true", help="tetap buat walau masih ada yang SALAH")
    a = p.parse_args()
    d = obe.muat(a.mk)
    keliru = [x for x in obe.periksa(d) if x[0] == "SALAH"]
    if keliru and not a.paksa:
        print("\n".join(f"SALAH {l}: {m}" for _, l, m in keliru))
        sys.exit("Perbaiki dulu, atau pakai --paksa untuk membuat draf.")
    os.makedirs(a.keluar, exist_ok=True)
    for j in a.jenis:
        if j in ("tugas", "rubrik", "kisi") and not d[j]:
            print(f"Dilewati: {j} belum ada isinya")
            continue
        latex.simpan(globals()[j](d), os.path.join(a.keluar, NAMA[j]), a.word)
