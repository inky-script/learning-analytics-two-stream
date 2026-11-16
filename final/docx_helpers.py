"""Tien ich python-docx dung chung cho bao cao tong ket NCKH va ban tom tat."""
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"; TEXT_W = 16.0
J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT


def set_font(obj, size=None, bold=None, italic=None, color=None):
    font = obj.font; font.name = FONT
    rpr = obj.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
    if rf is None: rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), FONT)
    if size: font.size = Pt(size)
    if bold is not None: font.bold = bold
    if italic is not None: font.italic = italic
    if color: font.color.rgb = RGBColor.from_string(color)


class Doc:
    def __init__(self, base=13, line=1.5, header_text=""):
        self.d = Document(); s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(3.5), Cm(2), Cm(2.5), Cm(2.5)
        self.W = 21 - 3.5 - 2
        st = self.d.styles
        set_font(st["Normal"], base); st["Normal"].paragraph_format.space_after = Pt(6); st["Normal"].paragraph_format.line_spacing = line
        for nm, sz, col, b4 in [("Heading 1", 14, "000000", 12), ("Heading 2", 13, "1F3864", 10), ("Heading 3", 13, "1F3864", 8)]:
            h = st[nm]; set_font(h, sz, True, nm == "Heading 3", col)
            h.paragraph_format.space_before = Pt(b4); h.paragraph_format.space_after = Pt(6); h.paragraph_format.keep_with_next = True
            h.paragraph_format.line_spacing = 1.3
        st["Heading 1"].paragraph_format.alignment = C
        set_font(st["List Bullet"], base)
        for nm in ("BangCaption", "HinhCaption"):
            cs = st.add_style(nm, WD_STYLE_TYPE.PARAGRAPH); cs.base_style = st["Normal"]; set_font(cs, base - 1, True)
            cs.paragraph_format.alignment = C; cs.paragraph_format.space_before = Pt(6); cs.paragraph_format.space_after = Pt(6)
        self.tab = {}; self.fig = {}; self.chap = 0
        if header_text:
            hp = s.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; set_font(hp.add_run(header_text), 9, italic=True, color="7F7F7F")
        fp = s.footer.paragraphs[0]; fp.alignment = C; self.field(fp, "PAGE")

    # ---------- van ban
    def runs(self, p, text, size=None, italic=False):
        for part in re.split(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*)", text):
            if not part: continue
            if part.startswith("**"): set_font(p.add_run(part[2:-2]), size, bold=True, italic=italic or None)
            elif part.startswith("*") and part.endswith("*") and len(part) > 2: set_font(p.add_run(part[1:-1]), size, italic=True)
            else: set_font(p.add_run(part), size, italic=italic or None)
        return p

    def p(self, text, align=J, size=None, italic=False, after=None, indent=True):
        q = self.d.add_paragraph(); q.alignment = align
        if indent and align == J: q.paragraph_format.first_line_indent = Cm(1)
        if after is not None: q.paragraph_format.space_after = Pt(after)
        return self.runs(q, text, size, italic)

    def b(self, text):
        q = self.d.add_paragraph(style="List Bullet"); q.alignment = J; q.paragraph_format.space_after = Pt(3); return self.runs(q, text)

    def h1(self, t, chapter=True):
        if chapter: self.chap += 1
        return self.d.add_heading(t, 1)

    def h2(self, t): return self.d.add_heading(t, 2)
    def h3(self, t): return self.d.add_heading(t, 3)

    def note(self, t):
        q = self.p(t, L, size=11, italic=True, after=8, indent=False); return q

    def page_break(self): self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def center(self, t, size=13, bold=False, italic=False, before=0, color=None):
        q = self.d.add_paragraph(); q.alignment = C; q.paragraph_format.space_before = Pt(before); q.paragraph_format.space_after = Pt(4)
        set_font(q.add_run(t), size, bold, italic, color); return q

    # ---------- bang & hinh (danh so theo chuong)
    def _num(self, store):
        store[self.chap] = store.get(self.chap, 0) + 1; return f"{self.chap}.{store[self.chap]}"

    def table_cap(self, t):
        n = self._num(self.tab); q = self.d.add_paragraph(style="BangCaption"); q.paragraph_format.keep_with_next = True
        set_font(q.add_run(f"Bảng {n}. {t}"), bold=True); return n

    def table(self, headers, rows, widths, left=(0,), fills=None, size=11, hl=()):
        t = self.d.add_table(rows=1 + len(rows), cols=len(headers)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        tot = sum(widths); ws = [Cm(self.W * w / tot) for w in widths]
        for ri, row in enumerate([headers] + rows):
            tr = t.rows[ri]
            if ri == 0:
                pr = tr._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); pr.append(th)
            for ci, val in enumerate(row):
                cell = tr.cells[ci]; cell.width = ws[ci]
                q = cell.paragraphs[0]; q.paragraph_format.space_after = Pt(0); q.paragraph_format.line_spacing = 1.05
                q.alignment = L if (ci in left and ri > 0) else C
                set_font(q.add_run(str(val)), size, bold=(ri == 0) or None, color="FFFFFF" if ri == 0 else None)
                if ri == 0: self.shade(cell, "1F3864")
                elif fills and fills.get((ri - 1, ci)): self.shade(cell, fills[(ri - 1, ci)])
                elif (ri - 1) in hl: self.shade(cell, "E2EFDA")
                elif ri % 2 == 0: self.shade(cell, "F2F2F2")
        self.d.add_paragraph().paragraph_format.space_after = Pt(0)

    def figure(self, path, title, w=15):
        q = self.d.add_paragraph(); q.alignment = C; q.paragraph_format.keep_with_next = True
        q.add_run().add_picture(str(path), width=Cm(min(w, self.W)))
        n = self._num(self.fig); c = self.d.add_paragraph(style="HinhCaption"); set_font(c.add_run(f"Hình {n}. {title}"), bold=True); return n

    @staticmethod
    def shade(cell, fill):
        tcPr = cell._tc.get_or_add_tcPr(); s = OxmlElement("w:shd")
        s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill); tcPr.append(s)

    def field(self, p, instr, placeholder="1"):
        r = p.add_run()
        for tag, extra in [("w:fldChar", {"w:fldCharType": "begin"}), ("w:instrText", None), ("w:fldChar", {"w:fldCharType": "separate"}),
                           ("w:t", None), ("w:fldChar", {"w:fldCharType": "end"})]:
            el = OxmlElement(tag)
            if extra:
                for k, v in extra.items(): el.set(qn(k), v)
            if tag == "w:instrText": el.set(qn("xml:space"), "preserve"); el.text = instr
            if tag == "w:t": el.text = placeholder
            r._r.append(el)

    def toc(self, instr): self.field(self.d.add_paragraph(), instr, "Nhấn chuột phải → Update Field để cập nhật.")

    def refs(self, items, size=12):
        for s in items:
            q = self.d.add_paragraph(); q.alignment = J; q.paragraph_format.left_indent = Cm(1); q.paragraph_format.first_line_indent = Cm(-1)
            q.paragraph_format.space_after = Pt(4); self.runs(q, s, size)

    def save(self, path, update_fields=True):
        if update_fields:
            s = OxmlElement("w:updateFields"); s.set(qn("w:val"), "true"); self.d.settings.element.append(s)
        self.d.save(path)
