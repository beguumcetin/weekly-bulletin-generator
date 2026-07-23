import os
from io import BytesIO

from docx import Document
from fpdf import FPDF

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
#PDF'te turkce karakterlerin (ı, ş, ğ, ç, ö, ü) dogru gorunmesi icin fpdf2'nin
#varsayilan fontlari (Helvetica vb.) yetmiyor - bu yuzden Unicode destekli
#DejaVu Sans fontunu projeye kendimiz ekledik (fonts/ klasoru)
FONT_REGULAR_PATH = os.path.join(SCRIPT_DIR, "fonts", "DejaVuSans.ttf")
FONT_BOLD_PATH = os.path.join(SCRIPT_DIR, "fonts", "DejaVuSans-Bold.ttf")


def _split_title_and_body(content):
    #bulten metni genelde "# Başlık\nTarih\n\nParagraf1\n\nParagraf2..." seklinde geliyor
    #(bkz. generate_bulletin.py'daki sistem talimati) - ilk satiri baslik olarak ayikliyoruz
    lines = content.strip().split("\n")
    if lines and lines[0].startswith("#"):
        title = lines[0].lstrip("#").strip()
        body = "\n".join(lines[1:]).strip()
    else:
        title = "Ekonomi Bülteni"
        body = content.strip()

    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    return title, paragraphs


def to_pdf(content):
    title, paragraphs = _split_title_and_body(content)

    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", "", FONT_REGULAR_PATH)
    pdf.add_font("DejaVu", "B", FONT_BOLD_PATH)

    pdf.set_font("DejaVu", "B", 16)
    pdf.multi_cell(0, 10, title)
    pdf.ln(4)

    pdf.set_font("DejaVu", "", 11)
    for paragraph in paragraphs:
        pdf.multi_cell(0, 7, paragraph)
        pdf.ln(3)

    return bytes(pdf.output())


def to_docx(content):
    title, paragraphs = _split_title_and_body(content)

    document = Document()
    document.add_heading(title, level=1)
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)

    buffer = BytesIO()
    document.save(buffer)
    buffer.seek(0)
    return buffer.read()
