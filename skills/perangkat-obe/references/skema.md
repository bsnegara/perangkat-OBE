# Isi mk.json

Contoh lengkap: `contoh/mk-contoh.json`. Salin susunannya, jangan salin isinya.

| Kunci | Isi |
| --- | --- |
| `format` | `"dikti"`, `"sinkron"`, atau `{"kolom": [...]}` untuk templat kampus |
| `institusi` | `perguruan_tinggi`, `fakultas`, `prodi`, `jenjang` |
| `mk` | `nama`, `kode`, `rumpun`, `sks_teori`, `sks_praktik`, `semester`, `tahun_akademik`, `tanggal`, `jumlah_minggu`, `pengembang`, `koordinator`, `kaprodi`, `pengampu` (daftar), `prasyarat`, `deskripsi`, `lms`, `media_lunak`, `media_keras` |
| `waktu` | Boleh kosong. Bawaan menit per sks per minggu: `tatap_muka` 50, `terstruktur` 60, `mandiri` 60, `praktik` 170 |
| `sumber_cpl` | Nama dokumen kurikulum asal CPL. Kosongkan bila CPL masih usulan |
| `cpl` | `kode`, `teks` |
| `cpmk` | `kode`, `teks`, `cpl` (daftar kode), `level` (C1-C6, A1-A5, atau P1-P5) |
| `sub` | `kode`, `teks`, `cpmk` (satu kode), `level`, `indikator` (daftar) |
| `bahan_kajian` | Daftar teks |
| `asesmen` | `kode`, `nama`, `bentuk`, `teknik`, `minggu` (saat dinilai), `bobot` per Sub-CPMK. Jumlah semua bobot 100 |
| `mingguan` | `minggu` (`3` atau `"3-5"`), `sub`, `materi`, `bentuk`, `metode`, `luring`, `daring`, `mandiri`, `kolaboratif`, `media`, `kriteria`, `pustaka` (nomor). `indikator` boleh kosong karena diambil dari Sub-CPMK. Untuk ujian cukup `minggu`, `evaluasi`, `sub` |
| `pustaka` | `utama`, `pendukung`. Nomornya berlanjut dari utama ke pendukung |
| `tugas` | `asesmen`, `judul`, `deskripsi`, `metode`, `luaran`, `jadwal`, `rujukan`, `rubrik`, `aturan_ai`, `lain` |
| `rubrik` | `kode`, `nama`, `asesmen`, `skala` (`nama`, `rentang`), `kriteria` (`nama`, `bobot`, `sub`, `deskriptor` sebanyak skala) |
| `kisi` | `asesmen`, `durasi`, `sifat`, `butir` (`no`, `sub`, `indikator`, `level`, `bentuk`, `skor`, `soal`, `kunci`) |
| `nilai` | `huruf` (`[["A", 85], ...]`), `ambang`, `target_persen`, `sumber` |
| `aturan` | Daftar aturan kontrak kuliah |

Kolom templat kampus: `{"judul": "Metode", "grup": "Pembelajaran", "isi": "luring", "lebar": 3}`. `grup` boleh kosong. Nilai `isi` yang tersedia: `minggu`, `sub`, `cpmk_sub`, `indikator`, `kriteria`, `kriteria_bobot`, `luring`, `luring_tugas`, `daring`, `mandiri`, `kolaboratif`, `media`, `materi`, `materi_pustaka`, `pustaka`, `bobot`, atau nama kunci tambahan yang ditulis sendiri di `mingguan`, misalnya `integrasi_islam`.
