"""Apply the page layout to a Word report made by pandoc. Usage: python scripts/format_report.py file.docx"""
import sys
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
f=sys.argv[1];d=Document(f)
for s in d.sections: s.page_width,s.page_height=Cm(21),Cm(29.7);s.left_margin=s.right_margin=Cm(2.2);s.top_margin=s.bottom_margin=Cm(2)
def font(st,sz=None):
    st.font.name='Calibri';rp=st.element.get_or_add_rPr();rf=rp.find(qn('w:rFonts'))
    for k in list(rf.attrib):
        if 'Theme' in k or 'theme' in k: del rf.attrib[k]
    for k in('ascii','hAnsi','cs','eastAsia'): rf.set(qn('w:'+k),'Calibri')
    if sz: st.font.size=Pt(sz)
    st.font.color.rgb=RGBColor(0x1f,0x1f,0x1f)
for st in d.styles:
    if st.type==1: font(st,{'Title':18,'Heading 1':14,'Date':10,'Image Caption':9}.get(st.name,10.5 if st.name in('Normal','Body Text','First Paragraph','Compact') else None))
for t in d.tables:
    pr=t._tbl.tblPr;b=OxmlElement('w:tblBorders')
    for e in('top','bottom','insideH'):
        x=OxmlElement('w:'+e)
        for k,v in(('val','single'),('sz','4'),('space','0'),('color','BFBFBF')): x.set(qn('w:'+k),v)
        b.append(x)
    pr.append(b)
    for i,row in enumerate(t.rows):
        c=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(c)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(2)
                if len(t.rows)<12 : p.paragraph_format.keep_with_next=i<len(t.rows)-1
                for r in p.runs: r.font.size=Pt(9);r.font.bold=(i==0) or r.font.bold
for p in d.paragraphs:
    if p.text.startswith('Table '): p.paragraph_format.keep_with_next=True
W=[1.9,3.6,3.5,1.4,1.2,1.5,1.8,2.0]
t=d.tables[0];t.autofit=False
for g,w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')),W): g.set(qn('w:w'),str(int(w*567)))
for row in t.rows:
    for c,w in zip(row.cells,W): c.width=Cm(w)
for t in d.tables:
    after=t._tbl.getnext()
    for q in d.paragraphs:
        if q._p is after: q.paragraph_format.space_before=Pt(9)
for s in d.inline_shapes:
    if s.width>Cm(16.4): s.height=int(s.height*Cm(16.4)/s.width);s.width=Cm(16.4)
d.save(f)
