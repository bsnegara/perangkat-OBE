---
name: evaluasi-cpl
description: Mengolah nilai mahasiswa menjadi ketercapaian Sub-CPMK, CPMK, dan CPL, lalu menyusun portofolio mata kuliah, rencana perbaikan (CQI), dan rekap CPL prodi. Pakai saat pengguna meminta menghitung ketercapaian CPL atau CPMK, membuat portofolio mata kuliah, laporan evaluasi akhir semester, atau rekap CPL untuk akreditasi. Untuk menyusun RPS dan rubrik, pakai perangkat-obe.
---

# Evaluasi CPL

Skrip ada di `${CLAUDE_SKILL_DIR}/../perangkat-obe/scripts/`. Diperlukan `mk.json` mata kuliah. Bila belum ada, susun dari RPS dan rencana asesmen pengguna mengikuti `${CLAUDE_SKILL_DIR}/../perangkat-obe/references/skema.md`.

**Gerbang keputusan.** Jangan langsung memakai nilai, RPS, atau `hasil.json` dari Google Drive, konektor lain, berkas proyek, folder komputer, atau percakapan lama. Tanya dulu apakah boleh dicari (kecuali pengguna sendiri yang memintanya), cari berdasarkan nama saja, tampilkan nama, lokasi, dan tanggalnya, lalu tunggu pengguna memilih. Buka hanya yang dipilih. Berkas yang diunggah di percakapan ini boleh langsung dibaca.

## Bahan dari dosen

- **Wajib:** buku nilai plugin ini atau daftar nilai (NIM, Nama, satu kolom per asesmen), arti nilai kosong, penyebab capaian yang belum tercapai, dan rencana perbaikan beserta penanggung jawab, waktu, dan buktinya.
- **Disarankan:** nilai per Sub-CPMK atau skor per butir soal, `mk.json`, serta hasil tindak lanjut semester lalu.
- **Rekap prodi:** `hasil.json` dari setiap mata kuliah, target CPL, dan rumus prodi.

Sebutkan yang belum ada di awal, bukan setelah portofolio jadi. Penyebab dan rencana perbaikan ditanyakan setelah hasil hitungan terlihat.

## Mata kuliah

1. **Masukkan nilai.** Bila pengguna sudah mengisi buku nilai dari plugin ini, langsung ke langkah 3. Bila nilainya di berkas lain, ubah ke CSV dengan kolom `NIM,Nama` dan satu kolom per asesmen dan Sub-CPMK, misalnya `UTS:Sub-1.2`, skala 0-100.
   - Bila hanya ada satu nilai per asesmen, pakai nama kolom `UTS`. Beri tahu pengguna bahwa nilai itu disalin ke semua Sub-CPMK dalam asesmen tersebut, sehingga capaiannya tidak bisa dibedakan. Bila ada skor per butir soal, hitung per Sub-CPMK dari kisi-kisi.
   - Sel kosong tetap kosong. Jangan mengisinya dengan 0, rata-rata, atau perkiraan. Tanyakan apakah kosong berarti tidak mengumpulkan atau belum dinilai.
2. `python3 .../buku_nilai.py mk.json --nilai nilai.csv --keluar 07-Buku-Nilai.xlsx`. Baca setiap baris PERHATIAN.
3. `python3 .../portofolio.py mk.json 07-Buku-Nilai.xlsx --keluar 08-Portofolio.pdf --hasil hasil.json`. Portofolio ditulis sebagai LaTeX lalu dikompilasi menjadi PDF; tambahkan `--word` bila perlu disunting.
4. **Analisis.** Tunjukkan CPMK dan Sub-CPMK yang belum tercapai, asesmen mana yang menurunkannya, dan berapa mahasiswa yang bernilai 0. Lalu tanyakan penyebabnya kepada dosen. Angka menunjukkan letak masalah, bukan sebabnya, jadi jangan menulis penyebab yang tidak disampaikan dosen. Usulan tindakan boleh diberikan sebagai pilihan.
5. Tulis jawaban dosen ke `evaluasi.json`, lalu jalankan langkah 3 lagi dengan `--evaluasi evaluasi.json`:

       {"analisis": {"Sub-2.3": "..."}, "tindak_lanjut_lalu": "...",
        "tindak_lanjut": [{"masalah": "...", "tindakan": "...", "bukti": "...", "pj": "...", "waktu": "..."}]}

Jangan mengubah nilai, ambang, atau bobot supaya target tercapai. Bila pengguna memintanya, jelaskan bahwa hasil yang belum tercapai beserta tindak lanjutnya justru bukti perbaikan berkelanjutan. Ambang boleh diubah hanya bila ketentuan prodinya memang berbeda, dan sumbernya dicatat di `nilai.sumber`.

## Prodi

    python3 .../rekap_prodi.py mk1/hasil.json mk2/hasil.json --target 75 --keluar Rekap-CPL-Prodi.xlsx

Target berasal dari prodi; tanpa `--target`, status tidak dinilai. Rekap memakai rata-rata berbobot (sks dikali bobot CPL di mata kuliah). Bila prodi punya rumus sendiri, ikuti rumus itu. Sebutkan mata kuliah yang belum masuk, dan jangan menyebut rekap sebagian sebagai ketercapaian CPL lulusan.

## Cara hitung yang perlu dijelaskan

- Capaian = rata-rata nilai berbobot dari semua asesmen yang mengukur Sub-CPMK, CPMK, atau CPL tersebut.
- Bobot Sub-CPMK yang mendukung dua CPL dibagi ke keduanya, jadi jumlah bobot CPL 100%. Bawaannya dibagi rata; pembagian lain diisi di `cpl_bobot` (lihat `skema.md` di skill perangkat-obe).
- Tercapai bila persentase mahasiswa di atas ambang memenuhi target. Rata-rata tinggi saja belum cukup.
- Mahasiswa yang nilainya kosong tidak ikut dihitung di capaian terkait, dan jumlahnya dilaporkan.

## Privasi

Nama dan NIM hanya ada di buku nilai. `portofolio.py`, `hasil.json`, dan rekap prodi memuat angka kelas saja. Sarankan mengganti nama dengan kode sebelum mengunggah bila kebijakan kampus mengharuskannya.
