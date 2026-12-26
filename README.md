# Perangkat OBE

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25658507.svg)](https://doi.org/10.5281/zenodo.25658507)

![Perangkat OBE](gambar/sampul.png)

Plugin Claude untuk dosen Indonesia. Anda memberi nama mata kuliah, sks, dan CPL prodi. Claude menyusun perangkat kuliahnya, memeriksa keselarasannya, lalu di akhir semester mengubah nilai menjadi ketercapaian CPL.

| Waktu | Dokumen |
| --- | --- |
| Sebelum semester | RPS beserta peta CPL, CPMK, dan Sub-CPMK; kontrak kuliah; rencana tugas; rubrik; kisi-kisi, soal, dan pedoman penskoran (PDF) |
| Selama semester | Jurnal perkuliahan (PDF), buku nilai berumus (Excel) |
| Akhir semester | Portofolio mata kuliah dan rencana perbaikan (PDF) |
| Tingkat prodi | Rekap ketercapaian CPL dari banyak mata kuliah (Excel) |

**Pasang di Claude:** aktifkan "Create and edit files" di Settings > Capabilities, buka Customize > Plugins > Add > Upload plugin, lalu pilih berkas ZIP plugin ini. ZIP dari tombol Code > Download ZIP di GitHub bisa langsung dipakai.

**Hasil akhir:** setiap dokumen ditulis sebagai LaTeX lalu dikompilasi menjadi PDF. Berkas `.tex` ikut disertakan. Minta "buat juga versi Word" bila perlu disunting. Bila LaTeX tidak tersedia, plugin membuat Word dan `.tex` yang bisa dikompilasi di Overleaf.

**Bahan yang disiapkan dosen:** [unduh formulirnya](formulir/Formulir-Bahan-Dosen.docx), isi yang Anda punya, lalu unggah ke Claude.

| Tingkat | Untuk menyusun RPS dan perangkatnya |
| --- | --- |
| Wajib | Nama mata kuliah, sks teori dan praktik, semester, prodi dan jenjang, serta kode dan bunyi CPL dari dokumen kurikulum |
| Disarankan | Templat RPS kampus, RPS lama, bahan kajian, pustaka utama, jenis dan bobot asesmen, kalender akademik, batas nilai huruf, ambang dan target capaian, aturan kelas, fasilitas, nama pengampu dan pejabat pengesah |
| Opsional | CPMK dan Sub-CPMK yang sudah ditetapkan, rubrik dan soal lama, ide tugas, logo, aturan pemakaian AI, hasil evaluasi sebelumnya |

Di akhir semester, siapkan nilai mahasiswa (sebaiknya per Sub-CPMK atau per butir soal), arti nilai yang kosong, penyebab capaian yang rendah, dan rencana perbaikannya. Untuk rekap prodi, siapkan `hasil.json` dari setiap mata kuliah.

**Mulai:** unggah RPS lama atau daftar CPL, lalu tulis salah satu:

- "Buatkan perangkat OBE lengkap untuk mata kuliah Basis Data, 3 sks, semester 3."
- "Periksa RPS ini, apakah CPL sampai asesmennya sudah selaras?"
- "Ini nilai kelas saya. Hitung ketercapaian CPL dan buatkan portofolionya."

**Yang diperiksa otomatis:** CPL tanpa CPMK, Sub-CPMK yang tidak pernah dinilai, bobot yang tidak berjumlah 100%, materi yang diujikan sebelum diajarkan, minggu yang kosong atau ganda, rubrik dan soal yang tidak sesuai bobotnya, kata kerja yang sulit diukur, serta beban 45 jam per sks.

**Format RPS:** tidak ada formulir RPS yang wajib secara nasional. Bawaannya mengikuti "Contoh RPS Model-1" di [Panduan Penyusunan Kurikulum Pendidikan Tinggi Edisi 5 (2024)](https://luk.staff.ugm.ac.id/atur/PanduanPenyusunanKurikulumPendidikanTinggiEdisi5-2024.pdf), Lampiran A. Susunan kolom bisa mengikuti templat kampus Anda.

**Gerbang keputusan:** Claude tidak langsung memakai berkas dari Google Drive, proyek, atau percakapan lama. Claude bertanya dulu, menunjukkan berkas yang ditemukan, lalu menunggu Anda memilih.

**Batas:** hasilnya rancangan yang harus ditinjau dosen dan disahkan prodi. CPL berasal dari dokumen kurikulum prodi. Batas nilai huruf, ambang, dan target bawaan hanyalah contoh. Plugin ini tidak menjamin hasil akreditasi.

**Privasi:** berkas diproses di akun Claude Anda sendiri dan skrip tidak mengirim data ke layanan lain. Nama dan NIM hanya tersimpan di buku nilai.

**Mencoba skripnya di komputer** dengan Python 3.9 atau lebih baru (`pip install python-docx openpyxl`) dan LaTeX, misalnya TeX Live:

    cd skills/perangkat-obe
    python3 scripts/periksa.py contoh/mk-contoh.json
    python3 scripts/dokumen.py contoh/mk-contoh.json --keluar perangkat
    python3 scripts/buku_nilai.py contoh/mk-contoh.json --nilai contoh/nilai-contoh.csv --keluar perangkat/07-Buku-Nilai.xlsx
    python3 scripts/portofolio.py contoh/mk-contoh.json perangkat/07-Buku-Nilai.xlsx --keluar perangkat/08-Portofolio.pdf --hasil perangkat/hasil.json

CPL, nama, dan nilai di folder contoh adalah buatan.

**Sitasi:** Benny Sukma Negara. (2026). *Perangkat OBE* (Versi 1.3.0) [Perangkat lunak]. Zenodo. https://doi.org/10.5281/zenodo.25658507

**Lisensi:** [MIT](LICENSE), hak cipta 2026 Benny Sukma Negara. Proyek mandiri, bukan produk resmi Anthropic.
