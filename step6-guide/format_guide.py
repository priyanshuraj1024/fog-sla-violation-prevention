"""Apply the page layout to the guide. Usage: python format_guide.py Team_Guide_v1.docx"""
import sys

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

# first header cell -> column widths in cm
WIDTHS = {"Word": (4, 12.4), "Date": (4, 12.4), "Setting": (3, 13.4), "Target": (4.6, 4.4, 2.2, 2.8, 2.4),
          "Group": (4.4, 12), "Test": (8, 8.4), "Change in the middle of a run": (8.4, 3.6, 4.4), "Say": (8.2, 8.2),
          "Folder": (4.4, 12), "To understand": (7, 9.4), "Person": (2, 5.6, 8.8), "Task": (11.4, 5)}

d = Document(sys.argv[1])
for s in d.sections:
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2.3)
    s.top_margin = s.bottom_margin = Cm(2)
SIZES = {"Title": 18, "Heading 1": 14, "Date": 10, "Image Caption": 9, "Normal": 10.5, "Body Text": 10.5,
         "First Paragraph": 10.5, "Compact": 10.5}
for st in d.styles:
    if st.type == 1:
        st.font.name = "Calibri"
        fonts = st.element.get_or_add_rPr().find(qn("w:rFonts"))
        for k in [k for k in fonts.attrib if "heme" in k]:
            del fonts.attrib[k]
        for k in ("ascii", "hAnsi", "cs", "eastAsia"):
            fonts.set(qn("w:" + k), "Calibri")
        st.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F)
        if st.name in SIZES:
            st.font.size = Pt(SIZES[st.name])
    elif st.name == "Verbatim Char":
        st.font.name, st.font.size = "Consolas", Pt(9.5)
for t in d.tables:
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH"):
        x = OxmlElement("w:" + edge)
        for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", "BFBFBF")):
            x.set(qn("w:" + k), v)
        borders.append(x)
    t._tbl.tblPr.append(borders)
    widths = WIDTHS[t.rows[0].cells[0].text]
    t.autofit = False
    for g, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        g.set(qn("w:w"), str(int(w * 567)))
    for i, row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, w in zip(row.cells, widths):
            cell.width = Cm(w)
            for p in cell.paragraphs:
                p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.keep_with_next = i < len(t.rows) - 1
                for r in p.runs:
                    r.font.size = Pt(9.5)
                    r.font.bold = i == 0 or r.font.bold
    previous, after = t._tbl.getprevious(), t._tbl.getnext()
    for q in d.paragraphs:
        if q._p is previous:
            q.paragraph_format.keep_with_next = True
        if q._p is after:
            q.paragraph_format.space_before = Pt(9)
for p in d.paragraphs:
    if p.runs and len(p.text) < 40 and all(r.bold for r in p.runs):
        p.paragraph_format.keep_with_next = True  # bold line that introduces a list
for s in d.inline_shapes:
    limit = Cm(15.5)
    if s.width > limit:
        s.height, s.width = int(s.height * limit / s.width), limit
d.save(sys.argv[1])
