---
name: perangkat-obe
description: Menyusun perangkat mata kuliah berbasis OBE (Outcome-Based Education) untuk dosen Indonesia dari satu sumber data, yaitu RPS, pemetaan CPL-CPMK-Sub-CPMK, kontrak kuliah, rencana tugas mahasiswa, rubrik, kisi-kisi dan soal, jurnal perkuliahan, dan buku nilai. Pakai saat pengguna meminta membuat, memperbaiki, atau memeriksa RPS, CPMK, Sub-CPMK, rubrik, kisi-kisi, kontrak kuliah, atau perangkat pembelajaran OBE. Untuk mengolah nilai menjadi ketercapaian CPL, pakai evaluasi-cpl.
---

# Perangkat OBE

Semua dokumen dibuat dari satu berkas `mk.json`, sehingga kode, bobot, dan minggu selalu sama. Kerjakan dari awal sampai dokumen jadi. Dosen memeriksa hasilnya, bukan mengisi formulir satu per satu.

Skrip ada di `${CLAUDE_SKILL_DIR}/scripts/` dan tidak memerlukan internet. Bila `python-docx` atau `openpyxl` belum ada, pasang dengan `pip install python-docx openpyxl`. PDF dibuat lewat LaTeX (`xelatex` atau `pdflatex`).

## 1. Kumpulkan bahan

**Gerbang keputusan.** Berkas yang diunggah di percakapan ini boleh langsung dibaca. Google Drive, konektor lain, berkas proyek, folder komputer, dan percakapan lama tidak boleh langsung dipakai:

1. Tanya dulu apakah pengguna ingin Claude mencari di sana. Lewati langkah ini bila pengguna sendiri yang memintanya.
2. Cari berdasarkan nama saja, lalu tampilkan yang ditemukan: nama berkas, lokasi, tanggal ubah, dan rencana pemakaiannya (sumber CPL, templat, isi RPS lama, atau nilai).
3. Berhenti dan minta pengguna memilih: berkas mana yang dipakai, atau tidak memakai satu pun.
4. Buka dan pakai hanya yang dipilih. Bila isinya ternyata lama, bertentangan, atau milik mata kuliah lain, tanyakan lagi sebelum dipakai.

Permintaan "kerjakan semuanya" tidak melewati gerbang ini. Di laporan akhir, sebutkan berkas luar yang dipakai.

Baca dulu semua yang diunggah: formulir bahan, RPS lama, dokumen kurikulum, templat kampus, silabus. Isi `mk.json` hanya dengan yang benar-benar ada di sana, lalu lihat kelengkapannya:

    python3 ${CLAUDE_SKILL_DIR}/scripts/bahan.py mk.json

- **BELUM** berarti belum ada; **TANYA** berarti tidak terlihat dari `mk.json`, jadi periksa di berkas pengguna atau tanyakan.
- Tunjukkan ringkasannya kepada pengguna: yang sudah ada, yang Wajib tetapi belum ada, dan yang akan diisi Claude atau nilai contoh.
- Tanyakan dalam satu pesan: semua yang Wajib dan belum ada, lalu yang Disarankan dan tidak bisa ditebak. Jangan menanyakan yang Opsional satu per satu.

Yang Wajib untuk RPS: nama mata kuliah, sks teori dan praktik, semester, prodi dan jenjang, serta CPL resmi yang dibebankan. Bila pengguna bertanya apa saja yang perlu disiapkan, atau belum punya bahan apa pun, berikan formulirnya:

    python3 ${CLAUDE_SKILL_DIR}/scripts/bahan.py --keluar Formulir-Bahan-Dosen

Bila pengguna ingin langsung jadi, lanjutkan dengan asumsi dan tandai:

- **CPL milik prodi.** Jangan mengarang CPL lalu menampilkannya sebagai CPL resmi. Bila belum ada, tulis usulan, awali teksnya dengan `USULAN:`, kosongkan `sumber_cpl`, dan sebutkan di laporan.
- Nama, NIP, kode mata kuliah, dan tanggal pengesahan yang tidak diketahui dikosongkan.
- Batas huruf dan ambang yang belum diketahui memakai bawaan skrip; `nilai.sumber` tetap kosong.

## 2. Rancang mundur

Baca `${CLAUDE_SKILL_DIR}/references/skema.md` dan lihat `contoh/mk-contoh.json`. Isi `mk.json` dengan urutan ini:

1. **CPL ke CPMK.** Tulis 3 sampai 5 CPMK. Setiap CPL yang dibebankan punya CPMK. Hubungkan hanya CPL yang benar-benar dinilai.
2. **CPMK ke Sub-CPMK.** Tulis 6 sampai 10, masing-masing satu kata kerja yang hasilnya terlihat. Hindari memahami, mengetahui, dan menguasai. Level tertinggi Sub-CPMK harus mencapai level CPMK-nya.
3. **Asesmen sebelum materi.** Tentukan bukti untuk tiap Sub-CPMK, lalu bagi bobot per Sub-CPMK sampai totalnya 100. Nilai kehadiran tidak membuktikan Sub-CPMK apa pun; bila kampus mewajibkannya, jelaskan hal ini kepada dosen.
4. **Rencana mingguan.** Sub-CPMK diajarkan sebelum dinilai. Isi kegiatan yang khas untuk materinya, bukan "ceramah dan diskusi" di semua baris.
5. **Tugas, rubrik, kisi-kisi, soal.** Setiap kriteria rubrik dan butir soal menunjuk satu Sub-CPMK. Porsi skor soal mengikuti bobot asesmen. Deskriptor menyebut perbedaan yang bisa dilihat, bukan hanya "sangat baik" dan "baik".
6. **Pustaka.** Pakai pustaka dari pengguna. Pustaka lain dicek dulu lewat pencarian web; bila tidak bisa dicek, tandai `(belum dicek)`. Jangan mengarang buku, edisi, atau DOI.

Hitung sendiri kunci jawaban soal hitungan, dengan kode bila perlu.

**Templat kampus.** Bila pengguna mengunggah templat, ikuti nama dan urutan kolomnya lewat `"format": {"kolom": [...]}`. Bila templat Word harus dipakai persis, isi salinannya dengan python-docx memakai data dari `mk.json`. Untuk PTKI, integrasi keislaman ditulis sebagai kolom atau materi tambahan bila kampus memintanya; ayat dan hadis harus dari sumber yang dicek.

## 3. Periksa

    python3 ${CLAUDE_SKILL_DIR}/scripts/periksa.py mk.json

Perbaiki semua SALAH. Untuk PERHATIAN, perbaiki atau jelaskan alasannya. Setelah itu baca ulang sendiri hal yang tidak bisa diperiksa skrip: apakah asesmen benar-benar mengukur kata kerja Sub-CPMK, dan apakah beban tugas masuk akal untuk sks-nya.

## 4. Buat dokumen

    python3 ${CLAUDE_SKILL_DIR}/scripts/dokumen.py mk.json --keluar perangkat
    python3 ${CLAUDE_SKILL_DIR}/scripts/buku_nilai.py mk.json --keluar perangkat/07-Buku-Nilai.xlsx

Setiap dokumen ditulis dulu sebagai LaTeX di `perangkat/latex/`, lalu dikompilasi menjadi PDF. PDF adalah hasil akhirnya; buku nilai tetap Excel karena berisi rumus. Tambahkan `--word` bila pengguna perlu menyunting atau kampus meminta Word.

- Bila muncul `PDF GAGAL`, baca pesannya, perbaiki isi `mk.json`, lalu ulangi. Bila LaTeX tidak terpasang, serahkan Word yang dibuat sebagai gantinya beserta berkas `.tex`, dan katakan terus terang bahwa PDF belum dibuat. Berkas `.tex` bisa dikompilasi di Overleaf.
- Perbaikan isi dilakukan di `mk.json`, bukan di `.tex`, karena `.tex` ditimpa setiap kali dibuat ulang.
- Rumus ditulis di antara `\\(` dan `\\)` di dalam JSON, misalnya `"Hitung \\(\\bar{x}\\)"`. Di Word rumus itu tampil sebagai kode.

Untuk sebagian saja, pakai `--jenis rps kontrak tugas rubrik kisi jurnal`. Daftar mahasiswa bisa dimasukkan lewat `--nilai daftar.csv` dengan kolom `NIM,Nama`.

Lihat halaman PDF sebelum diserahkan, dan tindak lanjuti semua PERHATIAN dari skrip, misalnya teks yang melewati kolom. Serahkan semua dokumen beserta `mk.json`, dan minta pengguna menyimpannya untuk revisi, semester berikutnya, dan pengolahan nilai.

## Memeriksa RPS yang sudah ada

Salin isi RPS ke `mk.json` apa adanya, termasuk kesalahannya, lalu jalankan `periksa.py`. Laporkan temuan beserta letaknya di dokumen asli dan usulan perbaikannya. Jangan mengubah CPL. Buat versi perbaikan hanya bila diminta. Periksa juga sisa salinan dari mata kuliah lain, misalnya deskripsi atau materi yang tidak cocok dengan nama mata kuliah.

## Laporan kepada dosen

1. Dokumen yang dibuat.
2. Tabel singkat CPL, CPMK, dan bobotnya.
3. **Perlu keputusan Anda:** CPL usulan, batas nilai, pustaka yang belum dicek, dan data yang dikosongkan.

RPS adalah rancangan yang disahkan dosen dan prodi. Jangan menyatakan dokumen sudah sesuai akreditasi atau sudah disahkan. Dasar aturan ada di `${CLAUDE_SKILL_DIR}/references/aturan.md`; baca sebelum menjawab pertanyaan tentang kewajiban atau format standar.
