# path: src/utils/daily_report.py
import io
from datetime import date
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def build_report_context(branch_name: str, report_date: date, student_count: int, items: list[dict]) -> dict:
    """Hisobot ma'lumotlarini yig'adi"""
    return {
        "branch_name": branch_name,
        "date": report_date.strftime("%Y-%m-%d"),
        "date_uz": report_date.strftime("%d.%m.%Y"),
        "student_count": student_count,
        "items": items,  # [{"product": str, "amount": float, "unit": str}]
    }


def generate_pdf(ctx: dict) -> bytes:
    """ReportLab yordamida professional PDF yaratadi"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
    )
    styles = getSampleStyleSheet()
    story = []

    # --- Sarlavha ---
    title_style = ParagraphStyle(
        "title", parent=styles["Heading1"],
        fontSize=14, alignment=1, spaceAfter=4
    )
    sub_style = ParagraphStyle(
        "sub", parent=styles["Normal"],
        fontSize=11, alignment=1, spaceAfter=12
    )
    story.append(Paragraph("KUNLIK MAHSULOT HISOBOTI", title_style))
    story.append(Paragraph(
        f"{ctx['branch_name']}  |  {ctx['date_uz']}  |  O'quvchilar: {ctx['student_count']} ta",
        sub_style
    ))

    # --- Jadval ---
    table_data = [["#", "Mahsulot nomi", "Miqdor"]]
    for i, item in enumerate(ctx["items"], 1):
        table_data.append([
            str(i),
            item["product"],
            f"{item['amount']:.2f} {item['unit']}"
        ])

    if not ctx["items"]:
        table_data.append(["", "Bu kun uchun ma'lumot yo'q", ""])

    col_widths = [1.2*cm, 10*cm, 4*cm]
    tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0),  colors.HexColor("#1a73e8")),
        ("TEXTCOLOR",    (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",     (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",     (0, 0), (-1, 0),  11),
        ("ALIGN",        (0, 0), (-1, -1), "CENTER"),
        ("ALIGN",        (1, 0), (1, -1),  "LEFT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5fb")]),
        ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#d0d7de")),
        ("FONTSIZE",     (0, 1), (-1, -1), 10),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 1.5*cm))

    # --- Imzo bloki ---
    sig_data = [
        ["Xo'jalik mudiri:", "_" * 25, "Topshirdim"],
        ["Oshxona xodimi:", "_" * 25, "Ishlataman"],
        ["Hamshira:",        "_" * 25, "Sifatli ekan"],
    ]
    sig_style = ParagraphStyle("sig", parent=styles["Normal"], fontSize=10)
    sig_tbl = Table(
        [[Paragraph(a, sig_style), Paragraph(b, sig_style), Paragraph(c, sig_style)]
         for a, b, c in sig_data],
        colWidths=[4*cm, 7*cm, 4.5*cm]
    )
    sig_tbl.setStyle(TableStyle([
        ("FONTSIZE",     (0, 0), (-1, -1), 10),
        ("TOPPADDING",   (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 10),
    ]))
    story.append(sig_tbl)

    doc.build(story)
    return buffer.getvalue()


def generate_docx(ctx: dict) -> bytes:
    """python-docx yordamida professional Word hujjati yaratadi"""
    doc = Document()

    # Sahifa sozlamalari
    section = doc.sections[0]
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)

    # Sarlavha
    h = doc.add_heading("KUNLIK MAHSULOT HISOBOTI", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h.runs[0].font.size = Pt(14)
    h.runs[0].font.color.rgb = RGBColor(0x1a, 0x73, 0xe8)

    sub = doc.add_paragraph(
        f"{ctx['branch_name']}  |  {ctx['date_uz']}  |  O'quvchilar: {ctx['student_count']} ta"
    )
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].font.size = Pt(11)
    doc.add_paragraph()

    # Jadval
    headers = ["#", "Mahsulot nomi", "Miqdor"]
    rows = ctx["items"] or []
    tbl = doc.add_table(rows=1, cols=3)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header qatori
    hdr_cells = tbl.rows[0].cells
    for i, h_text in enumerate(headers):
        hdr_cells[i].text = h_text
        run = hdr_cells[i].paragraphs[0].runs[0]
        run.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        tc = hdr_cells[i]._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "1a73e8")
        shd.set(qn("w:val"), "clear")
        tcPr.append(shd)

    if not rows:
        row_cells = tbl.add_row().cells
        row_cells[1].text = "Bu kun uchun ma'lumot yo'q"
    else:
        for i, item in enumerate(rows, 1):
            row_cells = tbl.add_row().cells
            row_cells[0].text = str(i)
            row_cells[1].text = item["product"]
            row_cells[2].text = f"{item['amount']:.2f} {item['unit']}"
            for cell in row_cells:
                cell.paragraphs[0].runs[0].font.size = Pt(10)

    # Ustun kengliklari
    for i, width in enumerate([Cm(1.5), Cm(9), Cm(4)]):
        for row in tbl.rows:
            row.cells[i].width = width

    doc.add_paragraph()
    doc.add_paragraph()

    # Imzo bloki
    sig_tbl = doc.add_table(rows=3, cols=3)
    sigs = [
        ("Xo'jalik mudiri:", "_" * 30, "Topshirdim"),
        ("Oshxona xodimi:", "_" * 30, "Ishlataman"),
        ("Hamshira:", "_" * 30, "Sifatli ekan"),
    ]
    for i, (label, line, desc) in enumerate(sigs):
        cells = sig_tbl.rows[i].cells
        cells[0].text = label
        cells[1].text = line
        cells[2].text = desc
        for cell in cells:
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(10)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
