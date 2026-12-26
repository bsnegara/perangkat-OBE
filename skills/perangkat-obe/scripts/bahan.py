#!/usr/bin/env python3
"""Daftar bahan yang disiapkan dosen.

Tanpa mk.json: membuat formulir isian (Word dan PDF).
Dengan mk.json: menunjukkan bahan mana yang sudah ada, dan apa akibatnya bila belum.
"""
import argparse

import obe

W, S, O = "Wajib", "Disarankan", "Opsional"
# (tahap, kelompok, [(bahan, tingkat, sumber atau contoh isian, bila kosong, letak di mk.json)])
BAHAN = [
    ("rps", "1. Identitas mata kuliah", [
        ("Nama mata kuliah", W, "Dokumen kurikulum", "Tidak bisa dikerjakan", "mk.nama"),
        ("Kode mata kuliah", S, "Dokumen kurikulum", "Dikosongkan", "mk.kode"),
        ("Jumlah sks, teori dan praktik dipisah", W, "Contoh: 2 teori, 1 praktik", "Beban belajar tidak bisa dihitung", "mk.sks_teori|mk.sks_praktik"),
        ("Semester", W, "Contoh: 3", "Tidak bisa dikerjakan dengan tepat", "mk.semester"),
        ("Tahun akademik, ganjil atau genap", S, "Kalender akademik", "Dikosongkan", "mk.tahun_akademik"),
        ("Program studi dan jenjang", W, "Contoh: Teknik Informatika, S1", "Level capaian tidak bisa disesuaikan", "institusi.prodi&institusi.jenjang"),
        ("Perguruan tinggi dan fakultas", S, "Untuk kepala dokumen", "Dikosongkan", "institusi.perguruan_tinggi&institusi.fakultas"),
        ("Rumpun mata kuliah", O, "Dokumen kurikulum", "Dikosongkan", "mk.rumpun"),
        ("Mata kuliah prasyarat", S, "Dokumen kurikulum", "Ditulis \"-\"", "mk.prasyarat"),
        ("Deskripsi singkat mata kuliah", O, "Dokumen kurikulum", "Disusun Claude, ditinjau dosen", "mk.deskripsi"),
        ("Dosen pengampu", S, "Nama lengkap dan gelar", "Dikosongkan", "mk.pengampu"),
        ("Pengembang RPS, koordinator RMK, dan ketua prodi", S, "Untuk kolom pengesahan", "Kolom tanda tangan kosong", "mk.pengembang&mk.koordinator&mk.kaprodi"),
        ("Tanggal penyusunan dan kode dokumen", O, "Penomoran dari prodi atau unit mutu", "Dikosongkan", "mk.tanggal&mk.kode_dokumen"),
        ("Logo perguruan tinggi", O, "Berkas PNG atau JPG", "Tertulis \"LOGO INSTITUSI\"", "institusi.logo"),
    ]),
    ("rps", "2. Kurikulum", [
        ("Kode dan bunyi CPL yang dibebankan pada mata kuliah ini", W, "Dokumen kurikulum atau peta CPL ke mata kuliah", "Claude hanya menulis USULAN yang belum resmi", "cpl"),
        ("Nama dan tahun dokumen kurikulum asal CPL", S, "Contoh: Kurikulum OBE 2024", "Sumber CPL tidak tercantum", "sumber_cpl"),
        ("CPMK dan Sub-CPMK", O, "Isi bila prodi sudah menetapkannya", "Disusun Claude, ditinjau dosen", "cpmk&sub"),
        ("Bahan kajian atau pokok bahasan wajib", S, "Dokumen kurikulum, silabus, atau RPS lama", "Disusun Claude, ditinjau dosen", "bahan_kajian"),
        ("Pembagian bobot bila satu Sub-CPMK mendukung dua CPL", O, "Keputusan dosen atau prodi", "Dibagi rata", "sub.cpl_bobot"),
    ]),
    ("rps", "3. Ketentuan kampus dan prodi", [
        ("Templat RPS resmi kampus", S, "Unit penjaminan mutu atau prodi", "Memakai contoh RPS Model-1 Dikti", "?"),
        ("Batas nilai huruf (A, B, C, dan seterusnya)", S, "Pedoman akademik", "Memakai batas CONTOH", "nilai.sumber"),
        ("Batas skor \"mencapai\" dan target persentase mahasiswa", S, "Dokumen mutu prodi", "Memakai CONTOH: skor 70, target 75%", "nilai.sumber"),
        ("Menit tatap muka, tugas, mandiri, dan praktik per sks", O, "Pedoman akademik", "Memakai 50, 60, 60, dan 170 menit", "?"),
        ("Aturan kehadiran, keterlambatan, remedial, dan keberatan nilai", S, "Pedoman akademik dan kesepakatan kelas", "Baris aturan di kontrak kuliah kosong", "aturan"),
        ("Aturan pemakaian AI oleh mahasiswa", O, "Kebijakan kampus atau dosen", "Tidak dicantumkan", "tugas.aturan_ai"),
        ("Ketentuan khusus, misalnya integrasi keislaman", O, "Ketentuan kampus", "Tidak dicantumkan", "?"),
    ]),
    ("rps", "4. Rencana kelas", [
        ("Jumlah minggu, serta minggu UTS dan UAS", S, "Kalender akademik", "Memakai 16 minggu, UTS minggu 8, UAS minggu 16", "mingguan"),
        ("Bentuk kuliah: luring, daring, atau campuran", S, "Contoh: 12 kali luring, 4 kali daring", "Dianggap luring", "mingguan.luring|mingguan.daring"),
        ("Metode yang diinginkan", O, "Contoh: proyek, studi kasus, praktikum", "Dipilih Claude, ditinjau dosen", "mingguan.metode"),
        ("Jumlah mahasiswa dan kemampuan awalnya", O, "Contoh: 40 orang, belum pernah belajar SQL", "Tidak diperhitungkan", "?"),
        ("Fasilitas: laboratorium, perangkat lunak, dan LMS", S, "Contoh: lab 30 komputer, Moodle", "Kegiatan memakai alat umum", "mk.lms"),
    ]),
    ("rps", "5. Penilaian dan tugas", [
        ("Jenis asesmen beserta bobotnya", S, "Isi di tabel C", "Disusun Claude, ditinjau dosen", "asesmen"),
        ("Bobot atau komponen yang diwajibkan kampus", S, "Contoh: UTS paling tinggi 30%", "Tidak ada batas yang dipakai", "?"),
        ("Tugas atau proyek yang ingin dipakai", O, "Isi di tabel E", "Disusun Claude, ditinjau dosen", "tugas"),
        ("Rubrik yang sudah ada", O, "Berkas Word, Excel, atau PDF", "Disusun Claude, ditinjau dosen", "rubrik"),
        ("Soal lama atau bank soal", O, "Berkas soal dan kuncinya", "Disusun Claude; dosen memeriksa kunci", "kisi"),
    ]),
    ("rps", "6. Pustaka", [
        ("Buku atau artikel utama", S, "Penulis, tahun, judul, edisi, penerbit", "Claude mencari usulan dan menandai yang belum dicek", "pustaka.utama"),
        ("Pustaka pendukung", O, "Termasuk karya dosen sendiri", "Dikosongkan atau diusulkan", "pustaka.pendukung"),
    ]),
    ("rps", "7. Bahan untuk perbaikan", [
        ("RPS semester lalu", S, "Word atau PDF", "Disusun dari awal", "?"),
        ("Hasil evaluasi, umpan balik mahasiswa, atau catatan auditor", O, "Portofolio lama atau laporan AMI", "Perbaikan tidak bisa ditelusuri", "?"),
    ]),
    ("akhir", "8. Akhir semester: nilai dan evaluasi", [
        ("Buku nilai dari plugin ini, atau daftar nilai dalam Excel/CSV", W, "Kolom NIM, Nama, dan satu kolom per asesmen", "Ketercapaian tidak bisa dihitung", "?"),
        ("Nilai yang dipisah per Sub-CPMK atau skor per butir soal", S, "Dari rubrik dan lembar koreksi", "Satu nilai disalin ke semua Sub-CPMK, jadi tidak bisa dibedakan", "?"),
        ("Arti nilai kosong: tidak mengumpulkan atau belum dinilai", W, "Keputusan dosen", "Claude bertanya; tidak diisi 0 sendiri", "?"),
        ("Berkas mk.json dari penyusunan RPS", S, "Disimpan bersama dokumen RPS", "Disusun ulang dari RPS", "?"),
        ("Penyebab capaian yang belum tercapai", W, "Analisis dosen", "Ditulis \"(penyebab diisi dosen)\"", "?"),
        ("Rencana perbaikan, penanggung jawab, waktu, dan buktinya", W, "Keputusan dosen", "Tabel perbaikan kosong", "?"),
        ("Hasil tindak lanjut semester lalu", S, "Portofolio semester lalu", "Diisi kemudian oleh dosen", "?"),
    ]),
    ("akhir", "9. Tingkat prodi: rekap CPL", [
        ("Berkas hasil.json dari setiap mata kuliah", W, "Dibuat plugin bersama portofolio", "Mata kuliah itu tidak masuk rekap", "?"),
        ("Target ketercapaian CPL dan rumus prodi", S, "Dokumen mutu prodi", "Status tercapai tidak dinilai", "?"),
    ]),
]


def ada(d, letak):
    """True, False, atau None bila harus ditanyakan ke dosen. '|' berarti salah satu, '&' berarti semua."""
    if letak == "?":
        return None
    if "&" in letak:
        return all(ada(d, x) for x in letak.split("&"))
    if "|" in letak:
        return any(ada(d, x) for x in letak.split("|"))
    kepala, _, ekor = letak.partition(".")
    isi = d.get(kepala)
    if kepala == "cpl":
        return bool(isi) and not any(str(c.get("teks", "")).startswith("USULAN") for c in isi)
    if not ekor:
        return bool(isi)
    if isinstance(isi, list):
        return any(x.get(ekor) for x in isi)
    return bool((isi or {}).get(ekor))


def status(d):
    for tahap, kelompok, butir in BAHAN:
        if tahap != "rps":
            continue
        print(f"\n{kelompok}")
        for nama, tingkat, _, kosong, letak in butir:
            x = ada(d, letak)
            tanda = "ADA  " if x else ("TANYA" if x is None else "BELUM")
            print(f"  {tanda} {nama} [{tingkat}]" + ("" if x else f" -> bila kosong: {kosong}"))


def formulir():
    import word
    doc = word.dokumen("Formulir bahan OBE")
    word.judul(doc, "BAHAN YANG DISIAPKAN DOSEN", "Perangkat Mata Kuliah Berbasis OBE")
    doc.add_paragraph("Isi yang Anda punya, lalu unggah formulir ini ke Claude bersama berkas pendukungnya. Untuk RPS, cukup bahan bertanda Wajib di bagian 1 dan 2; bahan lain membuat hasilnya lebih sesuai dengan kelas Anda. "
                      "Bagian 8 dan 9 baru diperlukan di akhir semester. Bagian yang kosong ditangani seperti tertulis di kolom terakhir.")
    doc.add_paragraph("Jangan menuliskan kata sandi atau data pribadi mahasiswa di formulir ini.")
    for _, kelompok, butir in BAHAN:
        if kelompok.startswith("8."):
            isian(doc, word)
            doc.add_page_break()
        doc.add_heading(kelompok, 2)
        word.tabel_data(doc, ["Bahan", "Isian dosen", "Sumber atau contoh", "Bila kosong"],
                        [[[f"**{n}**", t], "", s, k] for n, t, s, k, _ in butir], [4.6, 5, 3.6, 3.6], ukuran=8.5)
    return doc


def isian(doc, word):
    kosong = lambda n, k: [[""] * k for _ in range(n)]
    doc.add_page_break()
    doc.add_heading("Tabel A. CPL yang dibebankan pada mata kuliah (Wajib)", 2)
    word.tabel_data(doc, ["Kode CPL", "Bunyi CPL, disalin persis dari dokumen kurikulum"], kosong(5, 2), [2, 14])
    doc.add_heading("Tabel B. CPMK dan Sub-CPMK (Opsional)", 2)
    word.tabel_data(doc, ["Kode", "Bunyi CPMK atau Sub-CPMK", "Mendukung CPL atau CPMK"], kosong(8, 3), [2, 11, 3])
    doc.add_heading("Tabel C. Asesmen (Disarankan, jumlah bobot 100%)", 2)
    word.tabel_data(doc, ["Asesmen", "Bentuk (tes, tugas, proyek, praktik)", "Minggu", "Bobot (%)", "Kemampuan yang dinilai"],
                    [["Contoh: Kuis 1", "Tes tertulis", "5", "10", "Menormalkan tabel sampai 3NF"]] + kosong(7, 5), [3, 4, 1.6, 1.8, 6], tengah=(2, 3))
    doc.add_heading("Tabel D. Pokok bahasan per minggu (Disarankan)", 2)
    word.tabel_data(doc, ["Minggu", "Pokok bahasan", "Kegiatan atau tugas", "Luring / daring"], [[i, "", "", ""] for i in range(1, 17)], [1.5, 7, 5.5, 2.3], tengah=(0,))
    doc.add_heading("Tabel E. Tugas dan proyek (Opsional)", 2)
    word.tabel_data(doc, ["Judul", "Yang dikerjakan mahasiswa", "Hasil yang dikumpulkan", "Individu / kelompok", "Batas waktu"], kosong(4, 5), [3, 5, 3.5, 2.3, 2])
    doc.add_heading("Berkas yang dilampirkan", 2)
    for x in ("Dokumen kurikulum atau daftar CPL", "Peta CPL ke mata kuliah", "Templat RPS kampus", "RPS semester lalu", "Pedoman akademik (batas nilai dan aturan kelas)",
              "Kalender akademik", "Daftar pustaka", "Rubrik dan soal lama", "Hasil evaluasi semester lalu"):
        doc.add_paragraph("☐ " + x)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mk", nargs="?", help="mk.json; kosongkan untuk membuat formulir")
    p.add_argument("--keluar", default="Formulir-Bahan-Dosen", help="nama formulir tanpa akhiran")
    a = p.parse_args()
    if a.mk:
        status(obe.muat(a.mk))
    else:
        import latex
        latex.simpan(formulir(), a.keluar, word=True)
