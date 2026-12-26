"""Pembantu python-docx: halaman, tabel, dan sel."""
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ABU = "E7ECEF"
TENGAH = WD_ALIGN_PARAGRAPH.CENTER


def dokumen(judul_kaki, lanskap=False, ukuran=10):
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = (Cm(29.7), Cm(21)) if lanskap else (Cm(21), Cm(29.7))
    s.orientation = WD_ORIENT.LANDSCAPE if lanskap else WD_ORIENT.PORTRAIT
    s.left_margin = s.right_margin = Cm(1.5 if lanskap else 2.2)
    s.top_margin = s.bottom_margin = Cm(1.6 if lanskap else 2)
    g = doc.styles["Normal"]
    g.font.name, g.font.size = "Arial", Pt(ukuran)
    g.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    g.paragraph_format.space_after = Pt(4)
    for i, u in ((1, 14), (2, 11.5), (3, 10)):
        h = doc.styles[f"Heading {i}"]
        h.font.name, h.font.size, h.font.bold = "Arial", Pt(u), True
        h.font.color.rgb = RGBColor(0x14, 0x2B, 0x3A)
        h.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        for att in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            h.element.rPr.rFonts.attrib.pop(qn(f"w:{att}"), None)
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(12), Pt(4)
    doc.styles["Footer"].font.size = Pt(8)
    p = s.footer.paragraphs[0]
    r = p.add_run(judul_kaki + " | halaman ")
    r.font.size = Pt(8)
    r = p.add_run()
    r.font.size = Pt(8)
    for jenis, isi in (("begin", None), (None, "PAGE"), ("end", None)):
        e = OxmlElement("w:fldChar" if jenis else "w:instrText")
        if jenis:
            e.set(qn("w:fldCharType"), jenis)
        else:
            e.text = isi
        r._r.append(e)
    return doc


def lebar_isi(doc):
    s = doc.sections[0]
    return (s.page_width - s.left_margin - s.right_margin) / 360000


def warnai(sel, warna=ABU):
    e = OxmlElement("w:shd")
    e.set(qn("w:val"), "clear")
    e.set(qn("w:color"), "auto")
    e.set(qn("w:fill"), warna)
    sel._tc.get_or_add_tcPr().append(e)


def isi(sel, nilai, tebal=False, tengah=False, ukuran=None, latar=None):
    """nilai: teks, angka, atau daftar teks (satu paragraf per butir). **teks** di awal butir dicetak tebal."""
    butir = nilai if isinstance(nilai, (list, tuple)) else [nilai]
    butir = [str(b) for b in butir if b not in (None, "")] or [""]
    for i, b in enumerate(butir):
        p = sel.paragraphs[0] if i == 0 else sel.add_paragraph()
        p.paragraph_format.space_after = Pt(1.5)
        if tengah:
            p.alignment = TENGAH
        kepala, ekor = (b[2:].split("**", 1) if b.startswith("**") and "**" in b[2:] else ("", b))
        for teks, bold in ((kepala, True), (ekor, tebal)):
            if teks:
                r = p.add_run(teks)
                r.bold = bold
                if ukuran:
                    r.font.size = Pt(ukuran)
    if latar:
        warnai(sel, latar)


def tabel(doc, baris, kolom, lebar):
    t = doc.add_table(rows=baris, cols=kolom)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    total, ruang = sum(lebar), lebar_isi(doc)
    lebar = [x / total * ruang for x in lebar]
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), lebar):
        g.set(qn("w:w"), str(int(w * 567)))
    for r in t.rows:
        for sel, w in zip(r.cells, lebar):
            sel.width = Cm(w)
    return t


def atur_baris(baris, kepala=False):
    """Baris kepala diulang di tiap halaman; baris lain tidak dipotong di tengah."""
    pr = baris._tr.get_or_add_trPr()
    pr.append(OxmlElement("w:cantSplit"))
    if kepala:
        pr.append(OxmlElement("w:tblHeader"))


def tabel_data(doc, kepala, data, lebar, ukuran=9, tengah=()):
    t = tabel(doc, 1 + len(data), len(kepala), lebar)
    for sel, k in zip(t.rows[0].cells, kepala):
        isi(sel, k, tebal=True, tengah=True, ukuran=ukuran, latar=ABU)
    atur_baris(t.rows[0], kepala=True)
    for baris, d in zip(t.rows[1:], data):
        atur_baris(baris)
        for i, (sel, x) in enumerate(zip(baris.cells, d)):
            isi(sel, x, ukuran=ukuran, tengah=i in tengah)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def tabel_isian(doc, data, lebar=(1, 3), ukuran=9.5):
    t = tabel(doc, len(data), 2, lebar)
    for baris, (k, v) in zip(t.rows, data):
        isi(baris.cells[0], k, tebal=True, ukuran=ukuran, latar=ABU)
        isi(baris.cells[1], v, ukuran=ukuran)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def judul(doc, *baris):
    for i, b in enumerate(baris):
        p = doc.add_paragraph()
        p.alignment = TENGAH
        p.paragraph_format.space_after = Pt(2 if i < len(baris) - 1 else 10)
        r = p.add_run(b)
        r.bold = True
        r.font.size = Pt(13 if i == 0 else 11)


def tanda_tangan(doc, pihak):
    t = doc.add_table(rows=1, cols=len(pihak))
    atur_baris(t.rows[0])
    for sel, (jabatan, nama) in zip(t.rows[0].cells, pihak):
        isi(sel, [jabatan, " ", " ", " ", nama or "(............................)"], tengah=True)
