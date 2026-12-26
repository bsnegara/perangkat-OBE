#!/usr/bin/env python3
"""Membuat dokumen Word perangkat OBE dari mk.json.

Keluaran: RPS, kontrak kuliah, rencana tugas, rubrik, kisi-kisi dan soal, jurnal perkuliahan.
"""
import argparse
import os
import sys

import obe
import word
from obe import angka, daftar

# Susunan kolom tabel mingguan: (grup, judul, isi, lebar). Format bisa diganti lewat "format": {"kolom": [...]}.
FORMAT = {
    "dikti": [
        ("", "Mg ke-", "minggu", 1.1), ("", "Kemampuan akhir tiap tahapan belajar (Sub-CPMK)", "sub", 4),
        ("Penilaian", "Indikator", "indikator", 4), ("Penilaian", "Kriteria dan Teknik", "kriteria", 3.2),
        ("Bentuk Pembelajaran, Metode Pembelajaran, Penugasan Mahasiswa [Estimasi Waktu]", "Tatap muka (luring)", "luring_tugas", 5.2),
        ("Bentuk Pembelajaran, Metode Pembelajaran, Penugasan Mahasiswa [Estimasi Waktu]", "Daring", "daring", 2.8),
        ("", "Materi Pembelajaran [Pustaka]", "materi_pustaka", 4), ("", "Bobot Penilaian (%)", "bobot", 1.6)],
    "sinkron": [
        ("", "Mg ke-", "minggu", 1.1), ("", "CPMK dan/atau Sub-CPMK", "cpmk_sub", 3.5),
        ("", "Indikator Penilaian", "indikator", 3.6), ("", "Kriteria dan Bentuk Penilaian", "kriteria_bobot", 2.7),
        ("Sinkronus", "Tatap Muka Luring", "luring", 3), ("Sinkronus", "Tatap Muka Daring", "daring", 2.2),
        ("Asinkronus", "Mandiri", "mandiri", 2.7), ("Asinkronus", "Kolaboratif", "kolaboratif", 2.9),
        ("", "Media", "media", 2), ("", "Materi Pembelajaran / Bahan Kajian", "materi", 3.2), ("", "Referensi", "pustaka", 2)],
}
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


def sel_mingguan(d, m, jenis):
    sub, cpmk = obe.per_kode(d["sub"]), obe.per_kode(d["cpmk"])
    minggu = obe.minggu_list(m["minggu"])
    n, kode = len(minggu), daftar(m.get("sub"))
    jatuh = [a for a in d["asesmen"] if a.get("minggu") and int(a["minggu"]) in minggu]
    if m.get("evaluasi"):
        if jenis == "sub":
            return [f"**{m['evaluasi']}**"] + [", ".join(kode)]
        if jenis == "cpmk_sub":
            return [f"**{m['evaluasi']}**"] + [", ".join(kode)]
    if jenis == "minggu":
        return obe.teks_minggu(m["minggu"])
    if jenis == "sub":
        return [f"**{k}:** {sub[k]['teks']}" for k in kode]
    if jenis == "cpmk_sub":
        hasil = []
        for k in kode:
            c = cpmk[sub[k]["cpmk"]]
            hasil += [f"**{c['kode']}** ({', '.join(daftar(c['cpl']))})", f"**{k}:** {sub[k]['teks']}"]
        return hasil
    if jenis == "indikator":
        return daftar(m.get("indikator")) or ([] if m.get("evaluasi") else [i for k in kode for i in daftar(sub[k].get("indikator"))])
    if jenis in ("kriteria", "kriteria_bobot"):
        h = [f"**Kriteria:** {m['kriteria']}"] if m.get("kriteria") else []
        for a in jatuh:
            b = f" ({angka(obe.bobot_asesmen(a))}%)" if jenis == "kriteria_bobot" else ""
            h.append(f"**{a['kode']}:** {a['nama']}, {a.get('teknik', a.get('bentuk', ''))}{b}")
        return h
    if jenis in ("luring", "luring_tugas"):
        h = [f"**Bentuk:** {m['bentuk']}"] if m.get("bentuk") else []
        if m.get("metode"):
            h.append(f"**Metode:** {m['metode']}")
        h += daftar(m.get("luring"))
        if not m.get("evaluasi") and m.get("bentuk"):
            h.append(f"[TM: {waktu(d, n, 'tatap_muka')}]")
        if jenis == "luring_tugas":
            if m.get("mandiri"):
                h += [f"**Mandiri:** {'; '.join(daftar(m['mandiri']))}", f"[BM: {waktu(d, n, 'mandiri')}]" if obe.sks(d)[0] else ""]
            if m.get("kolaboratif"):
                h += [f"**Terstruktur:** {'; '.join(daftar(m['kolaboratif']))}", f"[PT: {waktu(d, n, 'terstruktur')}]" if obe.sks(d)[0] else ""]
        return h
    if jenis in ("mandiri", "kolaboratif"):
        h = daftar(m.get(jenis))
        return h + [f"[{waktu(d, n, 'mandiri' if jenis == 'mandiri' else 'terstruktur')}]"] if h and obe.sks(d)[0] else h
    if jenis == "bobot":
        b = sum(obe.bobot_asesmen(a) for a in jatuh)
        return angka(b) if b else ""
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
        for sel, (_, _, jenis, _) in zip(baris.cells, kolom):
            word.isi(sel, sel_mingguan(d, m, jenis), ukuran=8, tengah=jenis in ("minggu", "bobot", "pustaka"),
                     latar="F4F6F7" if m.get("evaluasi") else None)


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


def rps(d):
    ins, mk = d["institusi"], d["mk"]
    doc = word.dokumen(kaki(d, "RPS"), lanskap=True, ukuran=9)
    word.judul(doc, "RENCANA PEMBELAJARAN SEMESTER (RPS)", ins.get("perguruan_tinggi", "").upper(),
               f"{ins.get('fakultas', '')} | Program Studi {ins.get('prodi', '')} {ins.get('jenjang', '')}".strip())
    word.tabel_data(doc, ["Mata Kuliah", "Kode", "Rumpun MK", "Bobot (sks)", "Semester", "Tanggal Penyusunan"],
                    [[mk.get("nama"), mk.get("kode"), mk.get("rumpun"), teks_sks(d), mk.get("semester"), mk.get("tanggal")]],
                    [6, 2.5, 4, 3, 2, 4], tengah=(1, 3, 4, 5))
    word.tabel_data(doc, ["Pengembang RPS", "Koordinator Rumpun MK", "Ketua Program Studi"],
                    [[[" ", " ", mk.get(k) or "(tanda tangan dan nama)"] for k in ("pengembang", "koordinator", "kaprodi")]],
                    [1, 1, 1], tengah=(0, 1, 2))
    doc.add_heading("Capaian Pembelajaran", 2)
    word.tabel_data(doc, ["Kode", "CPL prodi yang dibebankan pada mata kuliah"],
                    [[c["kode"], c["teks"]] for c in d["cpl"]], [1.6, 20])
    if d.get("sumber_cpl"):
        doc.add_paragraph(f"Sumber CPL: {d['sumber_cpl']}")
    word.tabel_data(doc, ["Kode", "Capaian Pembelajaran Mata Kuliah (CPMK)", "Mendukung CPL", "Level", "Bobot (%)"],
                    [[c["kode"], c["teks"], ", ".join(daftar(c["cpl"])), c.get("level", ""), angka(obe.bobot_cpmk(d)[c["kode"]])] for c in d["cpmk"]],
                    [1.8, 14, 3, 1.5, 1.7], tengah=(2, 3, 4))
    word.tabel_data(doc, ["Kode", "Kemampuan akhir tiap tahapan belajar (Sub-CPMK)", "CPMK", "Level", "Bobot (%)"],
                    [[s["kode"], s["teks"], s["cpmk"], s.get("level", ""), angka(obe.bobot_sub(d)[s["kode"]])] for s in d["sub"]],
                    [1.8, 14, 3, 1.5, 1.7], tengah=(2, 3, 4))
    doc.add_heading("Korelasi CPMK terhadap Sub-CPMK", 3)
    s2c = {s["kode"]: s["cpmk"] for s in d["sub"]}
    matriks(doc, "CPMK", [c["kode"] for c in d["cpmk"]], list(s2c), lambda c, s: "✓" if s2c[s] == c else "")
    doc.add_heading("Deskripsi, Bahan Kajian, dan Pustaka", 2)
    pu, pp = d["pustaka"]["utama"], d["pustaka"]["pendukung"]
    word.tabel_isian(doc, [
        ("Deskripsi singkat", mk.get("deskripsi")), ("Bahan kajian", [f"{i}. {b}" for i, b in enumerate(daftar(d.get("bahan_kajian")), 1)]),
        ("Pustaka utama", [f"[{i}] {p}" for i, p in enumerate(pu, 1)]),
        ("Pustaka pendukung", [f"[{i}] {p}" for i, p in enumerate(pp, len(pu) + 1)]),
        ("Media", [f"**Perangkat lunak:** {mk.get('media_lunak', '-')}", f"**Perangkat keras:** {mk.get('media_keras', '-')}", f"**Laman kuliah:** {mk.get('lms', '-')}"]),
        ("Dosen pengampu", daftar(mk.get("pengampu"))), ("Mata kuliah prasyarat", mk.get("prasyarat") or "-")], lebar=(1, 5))
    doc.add_heading("Rencana Pembelajaran Mingguan", 2).paragraph_format.page_break_before = True
    tabel_mingguan(doc, d)
    w = d["waktu"]
    p = doc.add_paragraph()
    p.paragraph_format.space_before = word.Pt(6)
    p.add_run(f"TM: tatap muka {w['tatap_muka']} menit, PT: penugasan terstruktur {w['terstruktur']} menit, BM: belajar mandiri {w['mandiri']} menit per sks per minggu. "
              "Satu sks setara 45 jam per semester (Permendiktisaintek 39/2025 Pasal 15 ayat 6).").font.size = word.Pt(8)
    doc.add_heading("Rencana Asesmen", 2)
    word.tabel_data(doc, ["Kode", "Asesmen", "Bentuk", "Teknik dan instrumen", "Minggu", "Bobot (%)"],
                    [[a["kode"], a["nama"], a.get("bentuk"), a.get("teknik"), a.get("minggu"), angka(obe.bobot_asesmen(a))] for a in d["asesmen"]],
                    [1.5, 7, 3, 6, 1.6, 1.8], tengah=(4, 5))
    doc.add_heading("Sebaran bobot asesmen per Sub-CPMK (%)", 3)
    ases = obe.per_kode(d["asesmen"])
    matriks(doc, "Asesmen", list(ases), list(s2c), lambda a, s: ases[a]["bobot"].get(s, 0), jumlah=True)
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
            ("Mata kuliah", f"{mk.get('nama')} ({mk.get('kode')}), {teks_sks(d)} sks, semester {mk.get('semester')}"),
            ("Dosen pengampu", daftar(mk.get("pengampu"))), ("Bentuk tugas", a.get("bentuk")), ("Judul tugas", x["judul"]),
            ("Sub-CPMK", [f"**{k}:** {sub[k]['teks']}" for k in kode_sub]), ("Deskripsi tugas", x.get("deskripsi")),
            ("Metode pengerjaan", [f"{n}. {l}" for n, l in enumerate(daftar(x.get("metode")), 1)]),
            ("Bentuk dan format luaran", x.get("luaran")),
            ("Indikator, kriteria, bobot", [f"Bobot {angka(obe.bobot_asesmen(a))}% dari nilai akhir (" + ", ".join(f"{k} {angka(a['bobot'][k])}%" for k in kode_sub) + ")"]
             + ([f"Rubrik {x['rubrik']} di bawah"] if x.get("rubrik") else [])),
            ("Jadwal pelaksanaan", x.get("jadwal") or f"Dikumpulkan minggu ke-{a.get('minggu')}"),
            ("Pemakaian AI", x.get("aturan_ai")), ("Lain-lain", x.get("lain")),
            ("Daftar rujukan", [f"[{p}] {daftar_pustaka(d)[int(p) - 1]}" for p in daftar(x.get("rujukan"))])]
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
        f = os.path.join(a.keluar, NAMA[j] + ".docx")
        globals()[j](d).save(f)
        print("Dibuat:", f)
