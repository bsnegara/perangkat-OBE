"""Inti data perangkat OBE: memuat mk.json, menghitung bobot, dan memeriksa keselarasan.

Seluruh dokumen dibuat dari satu berkas mk.json supaya kode, bobot, dan minggu
selalu sama di RPS, rencana tugas, rubrik, kisi-kisi, dan buku nilai.
"""
import json
import re
from collections import Counter

KATA_TAK_TERUKUR = ("memahami", "mengetahui", "mengerti", "menguasai", "mempelajari", "menyadari", "mengenal")
BAWAAN_WAKTU = {"tatap_muka": 50, "terstruktur": 60, "mandiri": 60, "praktik": 170}
BAWAAN_HURUF = [["A", 85], ["B", 70], ["C", 60], ["D", 50], ["E", 0]]


def muat(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    for kunci in ("cpl", "cpmk", "sub", "asesmen", "mingguan", "tugas", "rubrik", "kisi"):
        d.setdefault(kunci, [])
    for kunci in ("institusi", "mk", "pustaka", "nilai"):
        d.setdefault(kunci, {})
    d["pustaka"].setdefault("utama", [])
    d["pustaka"].setdefault("pendukung", [])
    d["nilai"].setdefault("huruf", BAWAAN_HURUF)
    d["nilai"].setdefault("ambang", 70)
    d["nilai"].setdefault("target_persen", 75)
    for a in d["asesmen"]:
        a.setdefault("bobot", {})
    d["waktu"] = {**BAWAAN_WAKTU, **d.get("waktu", {})}
    d["mk"].setdefault("jumlah_minggu", 16)
    return d


def per_kode(daftar):
    return {x["kode"]: x for x in daftar}


def minggu_list(nilai):
    """Mengubah 3, "3", "3-5", atau [3, 4] menjadi daftar bilangan."""
    if isinstance(nilai, list):
        return [int(x) for x in nilai]
    m = re.fullmatch(r"\s*(\d+)\s*[-–]\s*(\d+)\s*", str(nilai))
    if m:
        return list(range(int(m[1]), int(m[2]) + 1))
    return [int(nilai)]


def teks_minggu(nilai):
    m = minggu_list(nilai)
    return str(m[0]) if len(m) == 1 else f"{m[0]}-{m[-1]}"


def daftar(nilai):
    if nilai in (None, ""):
        return []
    return list(nilai) if isinstance(nilai, list) else [nilai]


def bobot_asesmen(a):
    return sum(a.get("bobot", {}).values())


def bobot_sub(d):
    c = Counter()
    for a in d["asesmen"]:
        c.update(a.get("bobot", {}))
    return c


def bobot_cpmk(d):
    c, sub = Counter(), per_kode(d["sub"])
    for kode, b in bobot_sub(d).items():
        if kode in sub:
            c[sub[kode]["cpmk"]] += b
    return c


def bagi_cpl(d):
    """Pembagian bobot tiap Sub-CPMK ke CPL, seperti tabel korelasi di panduan Dikti.

    Memakai sub["cpl_bobot"] bila diisi; bila tidak, bobot dibagi rata ke CPL yang didukung CPMK-nya.
    """
    cpmk, bs, hasil = per_kode(d["cpmk"]), bobot_sub(d), {}
    for s in d["sub"]:
        tujuan = daftar(cpmk.get(s.get("cpmk"), {}).get("cpl"))
        hasil[s["kode"]] = s.get("cpl_bobot") or {x: bs[s["kode"]] / len(tujuan) for x in tujuan}
    return hasil


def bobot_cpl(d):
    c = Counter()
    for x in bagi_cpl(d).values():
        c.update(x)
    return c


def bagian_cpl(d, cpl, sub):
    """Porsi (0-1) bobot Sub-CPMK yang dihitung untuk satu CPL."""
    b = bobot_sub(d)[sub]
    return bagi_cpl(d)[sub].get(cpl, 0) / b if b else 0


def kolom_nilai(d):
    """Pasangan (asesmen, sub) yang berbobot: satu pasangan menjadi satu kolom buku nilai."""
    urut = {s["kode"]: i for i, s in enumerate(d["sub"])}
    hasil = []
    for a in d["asesmen"]:
        for s in sorted((k for k, b in a.get("bobot", {}).items() if b), key=lambda k: urut.get(k, 999)):
            hasil.append((a["kode"], s, a["bobot"][s]))
    return hasil


def sks(d):
    m = d["mk"]
    return float(m.get("sks_teori", 0)), float(m.get("sks_praktik", 0))


def jam_per_sks(d):
    """Jam belajar satu semester untuk tiap 1 sks teori dan praktik."""
    w, n = d["waktu"], d["mk"]["jumlah_minggu"]
    return (w["tatap_muka"] + w["terstruktur"] + w["mandiri"]) * n / 60, w["praktik"] * n / 60


def angka(x):
    x = round(float(x), 2)
    return str(int(x)) if x == int(x) else str(x).replace(".", ",")


def periksa(d):
    """Mengembalikan daftar (tingkat, letak, pesan). SALAH harus diperbaiki, PERHATIAN perlu dilihat dosen."""
    t = []
    salah = lambda letak, pesan: t.append(("SALAH", letak, pesan))
    awas = lambda letak, pesan: t.append(("PERHATIAN", letak, pesan))
    mk = d["mk"]

    for k in ("nama", "kode", "semester", "deskripsi"):
        if not mk.get(k):
            awas("Identitas", f"{k} mata kuliah belum diisi")
    if sum(sks(d)) <= 0:
        salah("Identitas", "sks_teori dan sks_praktik kosong")
    if not mk.get("pengampu"):
        awas("Identitas", "dosen pengampu belum diisi")

    for nama in ("cpl", "cpmk", "sub", "asesmen", "rubrik"):
        for kode, n in Counter(x["kode"] for x in d[nama]).items():
            if n > 1:
                salah(kode, f"kode dipakai {n} kali di {nama}")
        if nama != "rubrik" and not d[nama]:
            salah(nama.upper(), "belum ada isinya")

    cpl, cpmk, sub, ases = (per_kode(d[k]) for k in ("cpl", "cpmk", "sub", "asesmen"))

    # Rantai CPL, CPMK, Sub-CPMK
    if not d.get("sumber_cpl"):
        awas("CPL", "sumber_cpl kosong; CPL harus berasal dari dokumen kurikulum prodi")
    dipakai = set()
    for c in d["cpmk"]:
        if not daftar(c.get("cpl")):
            salah(c["kode"], "tidak terhubung ke CPL mana pun")
        for x in daftar(c.get("cpl")):
            dipakai.add(x)
            if x not in cpl:
                salah(c["kode"], f"merujuk {x} yang tidak ada di daftar CPL")
    for x in cpl:
        if x not in dipakai:
            salah(x, "dibebankan pada mata kuliah tetapi tidak punya CPMK")
    for s in d["sub"]:
        if s.get("cpmk") not in cpmk:
            salah(s["kode"], f"merujuk CPMK {s.get('cpmk')} yang tidak ada")
        if s.get("cpl_bobot"):
            if abs(sum(s["cpl_bobot"].values()) - bobot_sub(d)[s["kode"]]) > 0.01:
                salah(s["kode"], f"cpl_bobot berjumlah {angka(sum(s['cpl_bobot'].values()))}%, bobot Sub-CPMK {angka(bobot_sub(d)[s['kode']])}%")
            for x in s["cpl_bobot"]:
                if x not in daftar(cpmk.get(s.get("cpmk"), {}).get("cpl")):
                    salah(s["kode"], f"cpl_bobot menyebut {x}, padahal {s.get('cpmk')} tidak mendukungnya")
        if not s.get("indikator"):
            awas(s["kode"], "belum punya indikator")
    for c in cpmk:
        anak = [s for s in d["sub"] if s.get("cpmk") == c]
        if not anak:
            salah(c, "tidak punya Sub-CPMK")
        tk = [int(m[1]) for s in anak if (m := re.match(r"C([1-6])", str(s.get("level", ""))))]
        m = re.match(r"C([1-6])", str(cpmk[c].get("level", "")))
        if m and tk and max(tk) < int(m[1]):
            awas(c, f"berlevel C{m[1]}, tetapi Sub-CPMK tertingginya hanya C{max(tk)}")
    for x in d["cpmk"] + d["sub"]:
        for k in KATA_TAK_TERUKUR:
            if re.search(rf"\b{k}\b", x.get("teks", "").lower()):
                awas(x["kode"], f'kata "{k}" sulit diukur; pakai kata kerja yang hasilnya terlihat')
                break

    # Asesmen
    total = sum(bobot_asesmen(a) for a in d["asesmen"])
    if d["asesmen"] and abs(total - 100) > 0.01:
        salah("Asesmen", f"total bobot {angka(total)}%, seharusnya 100%")
    bs = bobot_sub(d)
    for kode in bs:
        if kode not in sub:
            salah("Asesmen", f"bobot diberikan ke {kode} yang tidak ada")
    for kode in sub:
        if bs.get(kode, 0) <= 0:
            salah(kode, "tidak pernah dinilai, jadi ketercapaiannya tidak bisa dihitung")

    # Rencana mingguan
    n = mk["jumlah_minggu"]
    hitung, mulai = Counter(), {}
    for m in d["mingguan"]:
        ml = minggu_list(m["minggu"])
        hitung.update(ml)
        for s in daftar(m.get("sub")):
            if s not in sub:
                salah(f"Minggu {teks_minggu(m['minggu'])}", f"merujuk {s} yang tidak ada")
            if not m.get("evaluasi"):
                mulai[s] = min(mulai.get(s, 99), ml[0])
        jumlah_pustaka = len(d["pustaka"]["utama"]) + len(d["pustaka"]["pendukung"])
        for p in daftar(m.get("pustaka")):
            if not 1 <= int(p) <= jumlah_pustaka:
                salah(f"Minggu {teks_minggu(m['minggu'])}", f"merujuk pustaka [{p}] yang tidak ada")
    kurang = [str(i) for i in range(1, n + 1) if not hitung[i]]
    ganda = [str(i) for i in sorted(hitung) if hitung[i] > 1]
    luar = [str(i) for i in sorted(hitung) if i > n or i < 1]
    if kurang:
        salah("Mingguan", "minggu belum terisi: " + ", ".join(kurang))
    if ganda:
        salah("Mingguan", "minggu terisi dua kali: " + ", ".join(ganda))
    if luar:
        salah("Mingguan", f"minggu di luar 1-{n}: " + ", ".join(luar))
    for kode in sub:
        if d["mingguan"] and kode not in mulai:
            salah(kode, "tidak pernah diajarkan di rencana mingguan")
    for a in d["asesmen"]:
        mg = a.get("minggu")
        if not mg:
            salah(a["kode"], "minggu pengumpulan atau pelaksanaan belum diisi")
            continue
        if not 1 <= int(mg) <= n:
            salah(a["kode"], f"dijadwalkan di minggu {mg}, di luar 1-{n}")
        for s in a.get("bobot", {}):
            if a["bobot"][s] and mulai.get(s, 0) > int(mg):
                salah(a["kode"], f"menilai {s} di minggu {mg}, padahal baru diajarkan minggu {mulai[s]}")

    # Tugas, rubrik, kisi-kisi
    rubrik = per_kode(d["rubrik"])
    for x in d["tugas"]:
        if x.get("asesmen") not in ases:
            salah("Rencana tugas", f"merujuk asesmen {x.get('asesmen')} yang tidak ada")
        if x.get("rubrik") and x["rubrik"] not in rubrik:
            salah("Rencana tugas", f"merujuk rubrik {x['rubrik']} yang tidak ada")
        if not x.get("rubrik"):
            awas(f"Tugas {x.get('asesmen')}", "belum punya rubrik")
    for r in d["rubrik"]:
        tot = sum(k.get("bobot", 0) for k in r["kriteria"])
        if abs(tot - 100) > 0.01:
            salah(r["kode"], f"bobot kriteria {angka(tot)}%, seharusnya 100%")
        for k in r["kriteria"]:
            if len(k["deskriptor"]) != len(r["skala"]):
                salah(r["kode"], f'kriteria "{k["nama"]}" punya {len(k["deskriptor"])} deskriptor untuk {len(r["skala"])} skala')
            if k.get("sub") and k["sub"] not in sub:
                salah(r["kode"], f"merujuk {k['sub']} yang tidak ada")
        for kode in daftar(r.get("asesmen")):
            if kode not in ases:
                salah(r["kode"], f"merujuk asesmen {kode} yang tidak ada")
            elif {k["sub"] for k in r["kriteria"] if k.get("sub")} != {s for s, b in ases[kode]["bobot"].items() if b}:
                awas(r["kode"], f"Sub-CPMK di rubrik berbeda dengan yang dinilai {kode}; nilai per Sub-CPMK tidak bisa dipisah")
    for u in d["kisi"]:
        a = ases.get(u["asesmen"])
        if not a:
            salah("Kisi-kisi", f"merujuk asesmen {u['asesmen']} yang tidak ada")
            continue
        skor = Counter()
        for b in u["butir"]:
            skor[b["sub"]] += b["skor"]
        tot = sum(skor.values())
        if tot != 100:
            awas(f"Kisi-kisi {a['kode']}", f"total skor {angka(tot)}, biasanya 100")
        for s in set(skor) | set(a["bobot"]):
            harap = a["bobot"].get(s, 0) / (bobot_asesmen(a) or 1) * 100
            nyata = skor[s] / (tot or 1) * 100
            if abs(harap - nyata) > 5:
                awas(f"Kisi-kisi {a['kode']}", f"porsi {s} di soal {angka(nyata)}%, di bobot asesmen {angka(harap)}%")

    # Beban belajar: 1 sks setara 45 jam per semester (Permendiktisaintek 39/2025 Pasal 15 ayat 6)
    for nama, besar, jam in zip(("teori", "praktik"), sks(d), jam_per_sks(d)):
        if besar and abs(jam - 45) > 1:
            awas("Beban belajar", f"1 sks {nama} dihitung {angka(jam)} jam per semester, aturannya 45 jam")
    if not d["nilai"].get("sumber"):
        awas("Penilaian", "batas huruf, ambang, dan target masih contoh; isi nilai.sumber setelah dicocokkan dengan pedoman kampus")
    return t
