import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

doc = docx.Document()
p = doc.add_paragraph("Test Paragraph")
table = doc.add_table(rows=2, cols=2)
# Test cell shading
shading = parse_xml(r'<w:shd {} w:fill="800000"/>'.format(nsdecls('w')))
table.cell(0, 0)._tc.get_or_add_tcPr().append(shading)
doc.save("data/processed/test_doc.docx")
print("Saved test_doc.docx successfully!")
