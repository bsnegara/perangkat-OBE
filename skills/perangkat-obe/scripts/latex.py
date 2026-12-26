"""Menulis dokumen python-docx sebagai LaTeX lalu mengompilasinya menjadi PDF.

Isi dokumen disusun sekali di dokumen.py dan portofolio.py; berkas ini hanya mengubah bentuknya.
"""
import os
import re
import shutil
import subprocess
from docx.oxml.ns import qn

EMU_CM, TWIP_CM = 360000, 567
SEL = 4  # jarak isi ke garis tabel (pt)

KHUSUS = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#", "%": r"\%", "_": r"\_",
          "^": r"\textasciicircum{}", "~": r"\textasciitilde{}", "\u00a0": "~", "\t": " ", "\n": r"\newline ", "\u200b": "",
          "’": "'", "‘": "`", "“": "``", "”": "''", "–": "--", "—": "---", "…": r"\ldots{}", "•": r"\textbullet{}",
          "☐": r"\kotak{}", "☑": r"\kotak{}", "°": r"\textdegree{}", "€": r"\texteuro{}", "′": r"\ensuremath{'}", "″": r"\ensuremath{''}"}
MATEMATIKA = {"≥": r"\geq", "≤": r"\leq", "≠": r"\neq", "≈": r"\approx", "×": r"\times", "÷": r"\div", "±": r"\pm", "−": "-", "→": r"\rightarrow",
              "←": r"\leftarrow", "↔": r"\leftrightarrow", "⇒": r"\Rightarrow", "∞": r"\infty", "∑": r"\sum", "∏": r"\prod", "∫": r"\int", "√": r"\surd",
              "∈": r"\in", "∉": r"\notin", "⊂": r"\subset", "⊆": r"\subseteq", "∪": r"\cup", "∩": r"\cap", "∅": r"\emptyset", "∀": r"\forall", "∃": r"\exists",
              "∧": r"\wedge", "∨": r"\vee", "¬": r"\neg", "∂": r"\partial", "∇": r"\nabla", "·": r"\cdot", "✓": r"\surd", "✔": r"\surd", "²": "^2", "³": "^3", "¹": "^1"}
MATEMATIKA.update({c: rf"\{n}" for c, n in zip("αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ", (
    "alpha beta gamma delta varepsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon varphi chi psi omega "
    "Gamma Delta Theta Lambda Xi Pi Sigma Phi Psi Omega").split())})
MATEMATIKA.update({c: f"_{i}" for i, c in enumerate("₀₁₂₃₄₅₆₇₈₉")})
MATEMATIKA.update({c: f"^{i}" for i, c in enumerate("⁰", 0)} | {c: f"^{i}" for i, c in enumerate("⁴⁵⁶⁷⁸⁹", 4)})
ARAB = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]+(?:[\s،؛]+[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]+)*")
RUMUS = re.compile(r"\\\((.+?)\\\)", re.S)
TERLARANG = re.compile(r"\\(input|include|read|write|open|def|edef|gdef|let|catcode|csname|special|immediate|usepackage|every|begin\s*\{(?!(?:[bpv]?matrix|cases|aligned)\}))")


def lolos(teks):
    """Teks biasa menjadi LaTeX. Rumus ditulis di antara \\( dan \\)."""
    hasil, akhir = [], 0
    for m in RUMUS.finditer(teks):
        if TERLARANG.search(m[1]):
            continue
        hasil += [_lolos(teks[akhir:m.start()]), f"\\({m[1]}\\)"]
        akhir = m.end()
    return "".join(hasil) + _lolos(teks[akhir:])


def _lolos(teks):
    hasil, akhir = "", 0
    for m in ARAB.finditer(teks):
        hasil += _latin(teks[akhir:m.start()]) + r"\arab{" + m[0] + "}"
        akhir = m.end()
    return hasil + _latin(teks[akhir:])


def _latin(teks):
    def kata(k):
        x = "".join(rf"\ensuremath{{{MATEMATIKA[c]}}}" if c in MATEMATIKA else KHUSUS.get(c, c) for c in k)
        x = re.sub(r"(?<!-)--(?!-)", "-{}-", x) if "--" in k else x
        # Alamat situs dan kode panjang boleh dipotong agar tidak keluar dari kolom
        return re.sub(r"(/|\.|\\_|-|=|\\&)(?=\w)", r"\1\\allowbreak{}", x) if len(k) > 25 else x
    return re.sub(r" {2,}", r"\\qquad ", re.sub(r"[^ ]+", lambda m: kata(m[0]), teks))


def perlu_xelatex(sumber):
    """pdflatex hanya mengenal huruf Latin; aksara lain memerlukan xelatex."""
    return any(ord(c) > 0x17f for c in sumber)


def helvetica():
    """Berkas .sty bisa ada tanpa fontnya, jadi yang dicari metriknya."""
    try:
        return bool(subprocess.run(["kpsewhich", "phvr8t.tfm"], capture_output=True).stdout.strip())
    except OSError:
        return True


# ---------- membaca docx ----------

def teks_run(p):
    """Isi paragraf: (teks LaTeX, ukuran huruf pertama)."""
    bagian, ukuran = [], None
    for r in p.iter(qn("w:r")):
        isi = ""
        for e in r:
            if e.tag == qn("w:t"):
                isi += e.text or ""
            elif e.tag == qn("w:instrText") and "PAGE" in (e.text or ""):
                bagian.append((r"\thepage{}", False))
        if not isi:
            continue
        pr = r.find(qn("w:rPr"))
        b = pr.find(qn("w:b")) if pr is not None else None
        s = pr.find(qn("w:sz")) if pr is not None else None
        if s is not None and ukuran is None:
            ukuran = int(s.get(qn("w:val"))) / 2
        tebal = b is not None and b.get(qn("w:val")) not in ("0", "false")
        if bagian and bagian[-1][1] == tebal and not bagian[-1][0].startswith(r"\thepage"):
            bagian[-1] = (bagian[-1][0] + isi, tebal)
        else:
            bagian.append((isi, tebal))
    return "".join(x if x == r"\thepage{}" else (rf"\textbf{{{lolos(x)}}}" if t else lolos(x)) for x, t in bagian), ukuran


def sifat(p):
    pr = p.find(qn("w:pPr"))
    ambil = lambda n: pr.find(qn(n)) if pr is not None else None
    gaya, jc = ambil("w:pStyle"), ambil("w:jc")
    ganti = any(b.get(qn("w:type")) == "page" for b in p.iter(qn("w:br")))
    return (gaya.get(qn("w:val")) if gaya is not None else ""), jc is not None and jc.get(qn("w:val")) == "center", ganti or ambil("w:pageBreakBefore") is not None


class Penulis:
    def __init__(self, doc, folder, nama):
        self.doc, self.folder, self.nama, self.gambar, self.pesan = doc, folder, nama, 0, []

    # ---------- gambar ----------
    def ambil_gambar(self, p):
        hasil = ""
        for g in p.iter(qn("a:blip")):
            bagian = self.doc.part.related_parts[g.get(qn("r:embed"))]
            akhiran = os.path.splitext(str(bagian.partname))[1].lower()
            if akhiran not in (".png", ".jpg", ".jpeg"):
                self.pesan.append(f"gambar {akhiran} dilewati, pakai PNG atau JPG")
                continue
            self.gambar += 1
            nama = f"{self.nama}-gambar{self.gambar}{akhiran}"
            with open(os.path.join(self.folder, nama), "wb") as f:
                f.write(bagian.blob)
            tinggi = next(p.iter(qn("wp:extent"))).get("cy")
            hasil += rf"\raisebox{{\dimexpr 1.5ex-\height\relax}}{{\includegraphics[height={int(tinggi) / EMU_CM:.2f}cm]{{{nama}}}}}"
        return hasil

    # ---------- tabel ----------
    def isi_sel(self, tc, lebar):
        """Paragraf dalam sel. \\par terakhir tidak ditulis supaya tidak menambah baris kosong."""
        blok, tengah, ukuran = [], False, None
        for e in tc:
            if e.tag == qn("w:p"):
                x, u = teks_run(e)
                x = self.ambil_gambar(e) + x
                ukuran = ukuran or u
                tengah = tengah or sifat(e)[1]
                blok.append(x if x.strip() else (r"\strut" if x else ""))
            elif e.tag == qn("w:tbl"):
                blok.append(self.tabel(e, lebar, bersarang=True))
        while blok and not blok[-1]:
            blok.pop()
        blok = [b for i, b in enumerate(blok) if b or i]
        return (rf"\huruf{{{ukuran:g}}}" if ukuran else "") + (r"\centering " if tengah else r"\raggedright ") + r"\par\vspace{1pt}".join(b or r"\strut" for b in blok) if blok else ""

    def baca_tabel(self, t):
        """Baris berisi sel (kolom awal, jumlah kolom, tc, gabung vertikal, warna)."""
        baris = []
        for tr in t.findall(qn("w:tr")):
            kol, isi = 0, []
            for tc in tr.findall(qn("w:tc")):
                pr = tc.tcPr
                span = pr.find(qn("w:gridSpan")) if pr is not None else None
                n = int(span.get(qn("w:val"))) if span is not None else 1
                vm = pr.find(qn("w:vMerge")) if pr is not None else None
                shd = pr.findall(qn("w:shd")) if pr is not None else []
                gabung = None if vm is None else ("mulai" if vm.get(qn("w:val")) == "restart" else "lanjut")
                warna = shd[-1].get(qn("w:fill")) if shd else None
                if gabung == "lanjut":
                    warna = next(s[4] for s in baris[-1] if s[0] == kol)
                isi.append((kol, n, tc, gabung, warna))
                kol += n
            baris.append(isi)
        return baris

    def tabel(self, t, ruang, bersarang=False):
        grid = [int(g.get(qn("w:w")) or 0) / TWIP_CM for g in t.tblGrid.findall(qn("w:gridCol"))]
        total = sum(grid) or 1
        lebar = [w / total * (ruang - (0.3 if bersarang else 0)) for w in grid]
        baris = self.baca_tabel(t)
        trs = t.findall(qn("w:tr"))
        gaya = t.tblPr.find(qn("w:tblStyle"))
        garis = gaya is not None and gaya.get(qn("w:val")) == "TableGrid"
        if not garis:
            sel = "&".join(self.isi_sel(s[2], lebar[s[0]]) for s in baris[0])
            return "\\par\\sisakan{3.5cm}\\bigskip\\noindent\\begin{tabular}{@{}" + "".join(rf"p{{\dimexpr {w:.3f}cm-2\tabcolsep}}" for w in lebar) + f"@{{}}}}\n{sel}\n\\end{{tabular}}\\par\n"
        n_kepala = 0
        while n_kepala < len(trs) and trs[n_kepala].find(qn("w:trPr")) is not None and trs[n_kepala].find(qn("w:trPr")).find(qn("w:tblHeader")) is not None:
            n_kepala += 1
        u = next((int(s.get(qn("w:val"))) / 2 for s in t.iter(qn("w:sz"))), None)
        kaki = r"\noalign{\vskip-\arrayrulewidth}\hline\endfoot\endlastfoot"  # tutup kotak di akhir tiap halaman
        keluar = [r"\hline" + (r"\endhead" + kaki if not n_kepala and not bersarang else "")]
        for i, b in enumerate(baris):
            sel, tinggi = [], "0pt"
            for kol, n, tc, gabung, warna in b:
                w = rf"\dimexpr {sum(lebar[kol:kol + n]):.3f}cm-2\tabcolsep-\arrayrulewidth\relax"
                isi = "" if gabung == "lanjut" else self.isi_sel(tc, sum(lebar[kol:kol + n]))
                if gabung:
                    awal = next(j for j in range(i, -1, -1) if any(s[0] == kol and s[3] == "mulai" for s in baris[j]))
                    akhir = i
                    while akhir + 1 < len(baris) and any(s[0] == kol and s[3] == "lanjut" for s in baris[akhir + 1]):
                        akhir += 1
                    jumlah = akhir - awal + 1
                    if warna:  # warna baris berikutnya menutupi teks, jadi teksnya ditulis di baris terakhir
                        asal = next(s[2] for s in baris[awal] if s[0] == kol)
                        geser, ganjal = self.posisi(baris[awal:akhir + 1], asal, lebar, kol, n)
                        isi = rf"\multirow{{-{jumlah}}}{{{w}}}[{geser}\baselineskip]{{{self.isi_sel(asal, 0)}}}{ganjal}" if i == akhir else ""
                        if ganjal and i == akhir:
                            tinggi = ganjal.split("{")[2].rstrip("}")
                    elif i == awal:
                        isi = rf"\multirow[t]{{{jumlah}}}{{{w}}}{{{isi}}}"
                isi = (rf"\cellcolor[HTML]{{{warna}}}" if warna else "") + isi
                sel.append(rf"\multicolumn{{{n}}}{{{'|' if kol == 0 else ''}p{{{w}}}|}}{{{isi}}}" if n > 1 else isi)
            # Warna sel menutupi garis di atasnya, jadi garis itu digambar ulang lewat kolom bantu selebar nol
            ulang = "".join(rf"\{'hspace*' if s[3] == 'lanjut' else 'ruas'}{{{sum(lebar[s[0]:s[0] + s[1]]):.3f}cm}}" for s in b) if any(s[4] for s in b) else ""
            keluar.append(" &\n".join(sel) + (rf" & \garisatas{{{tinggi}}}{{{ulang}}}" if ulang else " &") + r"\tabularnewline")
            keluar.append(self.garis(baris[i + 1] if i + 1 < len(baris) else None))
            if i + 1 == n_kepala and not bersarang:
                keluar.append(r"\endhead" + kaki)
        kolom = "|" + "".join(rf"p{{\dimexpr {w:.3f}cm-2\tabcolsep-\arrayrulewidth\relax}}|" for w in lebar) + "@{}l@{}"
        jenis = "tabular" if bersarang else "longtable"
        kepala = (rf"\huruf{{{u:g}}}" if u else "")
        isi = "\n".join(keluar)
        if bersarang:
            return rf"\vspace{{2pt}}{{{kepala}\begin{{tabular}}{{{kolom}}}" + f"\n{isi}\n" + r"\end{tabular}\vspace{3pt}}"
        return rf"{{{kepala}\begin{{{jenis}}}{{{kolom}}}" + f"\n{isi}\n\\end{{{jenis}}}}}\n"

    @staticmethod
    def garis(bawah):
        """Garis mendatar yang terputus di sel gabungan vertikal."""
        if bawah is None or not any(s[3] == "lanjut" for s in bawah):
            return r"\hline"
        pola = "|"
        for kol, span, _, gabung, warna in bawah:
            if gabung == "lanjut":
                pola += (rf">{{\arrayrulecolor[HTML]{{{warna}}}}}" + "-" * span + r">{\arrayrulecolor{black}}" if warna else "~" * span) + "|"
            else:
                pola += "-" * span + "|"
        return rf"\hhline{{{pola}~}}"

    @staticmethod
    def posisi(baris, asal, lebar, kol, n):
        """Geseran agar judul gabungan tepat di tengah, dan ganjal bila judulnya lebih tinggi daripada baris di sampingnya."""
        def jumlah(tc, w):
            muat, total = max(int(w * 6.1) - 1, 4), 0  # sekitar 6 huruf tebal 8 pt per cm
            for p in tc.findall(qn("w:p")):
                x, total = 0, total + 1
                for k in "".join(e.text or "" for e in p.iter(qn("w:t"))).split():
                    if x and x + len(k) + 1 > muat:
                        x, total = 0, total + 1
                    x += len(k) + 1
            return total
        perlu = jumlah(asal, sum(lebar[kol:kol + n]))
        tinggi = [max([jumlah(s[2], sum(lebar[s[0]:s[0] + s[1]])) for s in b if s[3] is None] or [1]) for b in baris]
        kurang = max(perlu - sum(tinggi), 0)
        geser = (sum(tinggi[:-1]) - len(tinggi) + 1 + kurang - (tinggi[-1] - 1)) / 2
        return f"{geser:g}", rf"\rule{{0pt}}{{{1 + kurang}\baselineskip}}" if kurang else ""

    # ---------- dokumen ----------
    def badan(self):
        s = self.doc.sections[0]
        ruang = (s.page_width - s.left_margin - s.right_margin) / EMU_CM
        hasil, nomor, kosong_boleh = [], 0, False
        for e in self.doc.element.body:
            if e.tag == qn("w:tbl"):
                hasil.append(self.tabel(e, ruang))
                kosong_boleh = False
            elif e.tag == qn("w:p"):
                x, u = teks_run(e)
                x = self.ambil_gambar(e) + x
                gaya, tengah, ganti = sifat(e)
                if ganti:
                    hasil.append(r"\clearpage")
                if not x:
                    continue
                nomor = nomor + 1 if gaya == "ListNumber" else 0
                if gaya.startswith("Heading"):
                    hasil.append(rf"\judul{{{ {'Heading1': 14, 'Heading2': 11.5}.get(gaya, 10):g}}}{{{x}}}")
                elif gaya in ("ListBullet", "ListNumber"):
                    hasil.append(rf"\butir{{{r'\textbullet' if gaya == 'ListBullet' else f'{nomor}.'}}}{{{x}}}")
                elif tengah:
                    hasil.append(rf"{{\centering{rf'\huruf{{{u:g}}}' if u else ''} {x}\par}}\vspace{{2pt}}")
                else:
                    hasil.append(rf"{{{rf'\huruf{{{u:g}}}' if u else ''}\noindent {x}\par}}\vspace{{3pt}}")
        return "\n".join(hasil)

    def sumber(self):
        s, isi = self.doc.sections[0], self.badan()
        cm = lambda x: f"{x / EMU_CM:.2f}cm"
        ukuran = self.doc.styles["Normal"].font.size.pt
        kaki = teks_run(s.footer.paragraphs[0]._p)[0]
        return PEMBUKA % {"w": cm(s.page_width), "h": cm(s.page_height), "l": cm(s.left_margin), "t": cm(s.top_margin), "arab": FONT_ARAB() if ARAB.search(isi) else "",
                          "u": f"{ukuran:g}", "helvet": r"\usepackage[scaled=.95]{helvet}" if helvetica() else r"\IfFileExists{lmodern.sty}{\usepackage{lmodern}}{}", "sel": SEL, "kaki": kaki} + isi + "\n\\end{document}\n"


def FONT_ARAB():
    ada = _fc(":lang=ar")
    for f in ("Amiri", "Scheherazade New", "Noto Naskh Arabic", "Traditional Arabic", "FreeSerif", "DejaVu Sans"):
        if f in ada:
            return rf"\newfontfamily\hurufarab[Script=Arabic,Scale=1.25]{{{f}}}\TeXXeTstate=1 \newcommand{{\arab}}[1]{{{{\hurufarab\beginR #1\endR}}}}"
    return r"\newcommand{\arab}[1]{#1}"


def _fc(pola):
    try:
        x = subprocess.run(["fc-list", pola, "family"], capture_output=True, text=True).stdout
    except OSError:
        return set()
    return {b.strip() for a in x.splitlines() for b in a.split(",")}


PEMBUKA = r"""%% Dibuat otomatis oleh plugin Perangkat OBE. Kompilasi dua kali dengan pdflatex (atau xelatex bila memuat aksara Arab).
\documentclass[10pt]{article}
\usepackage{iftex}
\usepackage[paperwidth=%(w)s,paperheight=%(h)s,hmargin=%(l)s,top=%(t)s,bottom=%(t)s,footskip=0.8cm]{geometry}
\ifPDFTeX
  \usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage{textcomp}
  %(helvet)s
\else
  \usepackage{fontspec}
  \IfFontExistsTF{TeX Gyre Heros}{\setsansfont{TeX Gyre Heros}}{\IfFontExistsTF{Liberation Sans}{\setsansfont{Liberation Sans}}{\IfFontExistsTF{Arial}{\setsansfont{Arial}}{}}}
\fi
\renewcommand{\familydefault}{\sfdefault}
\usepackage{amsmath,amssymb,graphicx,array,longtable,multirow,hhline,fancyhdr}
\usepackage[table]{xcolor}
%(arab)s
\definecolor{tinta}{HTML}{142B3A}
\newcommand{\huruf}[1]{\fontsize{#1}{\dimexpr #1pt*6/5\relax}\selectfont}
\newcommand{\kotak}{\fbox{\rule{0pt}{0.9ex}\rule{0.9ex}{0pt}}\hspace{0.3em}}
\makeatletter
\newcommand{\garisatas}[2]{\dimen0=\ht\@arstrutbox \ifdim\dimen0<#1\dimen0=#1\fi\smash{\llap{\raise\dimen0\hbox{#2}}}}
\newcommand{\ruas}[1]{\rule{#1}{\arrayrulewidth}}
\makeatother
\newcommand{\sisakan}[1]{\par\ifdim\dimexpr\pagegoal-\pagetotal\relax<#1\clearpage\fi}
\newcommand{\judul}[2]{\sisakan{3cm}\vspace{8pt}{\noindent\huruf{#1}\bfseries\color{tinta}#2\par}\nopagebreak\vspace{4pt}}
\newcommand{\butir}[2]{{\noindent\hangindent=1.4em\hangafter=1\makebox[1.4em][l]{#1}#2\par}\vspace{2pt}}
\setlength{\parindent}{0pt}\setlength{\tabcolsep}{%(sel)spt}\setlength{\extrarowheight}{2pt}
\setlength{\LTpre}{2pt}\setlength{\LTpost}{8pt}\setlength{\LTleft}{0pt}\setlength{\LTright}{0pt}\setlength{\fboxsep}{0pt}
\hyphenpenalty=10000 \exhyphenpenalty=10000 \sloppy \raggedbottom \frenchspacing \setlength{\arrayrulewidth}{0.5pt}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}\setlength{\headheight}{0pt}
\fancyfoot[L]{\huruf{8}%(kaki)s}
\begin{document}\huruf{%(u)s}
"""


def kompilasi(tex, mesin):
    """Mengembalikan (berhasil, catatan)."""
    folder, nama = os.path.split(os.path.abspath(tex))
    dasar = os.path.join(folder, os.path.splitext(nama)[0])
    for _ in range(4):
        try:
            subprocess.run([mesin, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", nama], cwd=folder, capture_output=True, timeout=180, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return False, ["kompilasi melewati 3 menit"]
        with open(dasar + ".log", encoding="utf-8", errors="replace") as f:
            log = f.read()
        if re.search(r"^!|Fatal error|Emergency stop", log, re.M):
            return False, re.findall(r"^!.*(?:\n.*){0,3}", log, re.M)[:2] or ["kompilasi gagal"]
        if not re.search(r"Rerun|Table widths have changed", log):
            break
    catatan = []
    if any(float(x) > 3 for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt", log)):
        catatan.append("ada teks yang melewati lebar kolom, periksa PDF")
    if any(float(x) > 15 for x in re.findall(r"Overfull \\vbox \(([\d.]+)pt", log)):
        catatan.append("ada baris tabel yang lebih tinggi dari satu halaman, pecah barisnya")
    hilang = sorted(set(re.findall(r"Missing character: There is no (\S+)", log)))
    if hilang:
        catatan.append("huruf tidak tersedia di font: " + " ".join(hilang))
    for x in (dasar + ".aux", dasar + ".log", os.path.join(folder, "missfont.log")):
        if os.path.exists(x):
            os.remove(x)
    return True, catatan


def simpan(doc, dasar, word=False):
    """Menulis latex/<nama>.tex dan <nama>.pdf; <nama>.docx dibuat bila diminta atau bila PDF gagal."""
    folder, nama = os.path.split(dasar)
    lat = os.path.join(folder, "latex")
    os.makedirs(lat, exist_ok=True)
    tex = os.path.join(lat, nama + ".tex")
    penulis = Penulis(doc, lat, nama)
    sumber = penulis.sumber()
    with open(tex, "w", encoding="utf-8") as f:
        f.write(sumber)
    mesin = [m for m in (("xelatex",) if perlu_xelatex(sumber) else ("xelatex", "pdflatex")) if shutil.which(m)]
    berhasil, catatan = False, ["LaTeX (xelatex atau pdflatex) tidak terpasang"]
    for m in mesin:
        berhasil, catatan = kompilasi(tex, m)
        if berhasil:
            break
    if berhasil:
        os.replace(os.path.join(lat, nama + ".pdf"), dasar + ".pdf")
        print("Dibuat:", dasar + ".pdf")
    else:
        print(f"PDF GAGAL {nama}:", "; ".join(catatan))
        print("Sumber LaTeX tersedia:", tex)
    if word or not berhasil:
        doc.save(dasar + ".docx")
        print("Dibuat:", dasar + ".docx")
    for x in penulis.pesan + (catatan if berhasil else []):
        print(f"PERHATIAN {nama}: {x}")
    return berhasil
