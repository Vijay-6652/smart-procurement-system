"""
PDF generation utilities using ReportLab.
"""
from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph,
    Spacer, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT


NAVY = colors.HexColor('#0F2A4A')
TEAL = colors.HexColor('#1E88E5')
LIGHT_GREY = colors.HexColor('#F5F7FA')
MID_GREY = colors.HexColor('#DEE2E6')
WHITE = colors.white


def _base_doc(buffer, title):
    return SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=20*mm, bottomMargin=20*mm,
        title=title
    )


def _header_table(title, subtitle=None):
    styles = getSampleStyleSheet()
    header_style = ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=18,
                                   textColor=WHITE, leading=22)
    sub_style = ParagraphStyle('s', fontName='Helvetica', fontSize=10,
                                textColor=WHITE, leading=14)
    content = [[Paragraph(f'ProcureSphere', header_style)],
               [Paragraph(title, ParagraphStyle('t', fontName='Helvetica-Bold',
                                                 fontSize=13, textColor=TEAL, leading=16))]]
    if subtitle:
        content.append([Paragraph(subtitle, sub_style)])

    t = Table([[Paragraph('ProcureSphere', header_style),
                Paragraph(title, ParagraphStyle('t2', fontName='Helvetica-Bold',
                                                  fontSize=13, textColor=TEAL,
                                                  alignment=TA_RIGHT, leading=16))]],
              colWidths=['*', '*'])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), NAVY),
        ('ROWPADDING', (0, 0), (-1, -1), 12),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    return t


def generate_po_pdf(po):
    """
    Generate a Purchase Order PDF and return bytes.
    """
    buffer = BytesIO()
    doc = _base_doc(buffer, f'Purchase Order {po.po_number}')
    styles = getSampleStyleSheet()
    story = []

    # Header
    story.append(_header_table(f'Purchase Order', f'Reference: {po.po_number}'))
    story.append(Spacer(1, 12))

    # Meta table
    meta = [
        ['PO Number:', po.po_number, 'Date:', po.created_at.strftime('%d %b %Y')],
        ['Status:', po.status, 'Delivery Date:', str(po.delivery_date) if po.delivery_date else 'TBD'],
        ['Officer:', po.officer.full_name, 'Supplier:', po.supplier.company_name],
    ]
    meta_t = Table(meta, colWidths=[45*mm, 60*mm, 40*mm, 55*mm])
    meta_t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (0, -1), NAVY),
        ('TEXTCOLOR', (2, 0), (2, -1), NAVY),
        ('GRID', (0, 0), (-1, -1), 0.5, MID_GREY),
        ('BACKGROUND', (0, 0), (0, -1), LIGHT_GREY),
        ('BACKGROUND', (2, 0), (2, -1), LIGHT_GREY),
        ('ROWPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_t)
    story.append(Spacer(1, 16))

    # Supplier info
    supplier = po.supplier
    story.append(Paragraph('Bill To / Supplier', ParagraphStyle('sh', fontName='Helvetica-Bold',
                                                                  fontSize=11, textColor=NAVY)))
    story.append(Spacer(1, 4))
    info_data = [
        [f'{supplier.company_name}'],
        [f'Contact: {supplier.contact_person}'],
        [f'Email: {supplier.email}'],
        [f'GST: {supplier.gst_id or "N/A"}'],
    ]
    for row in info_data:
        story.append(Paragraph(row[0], styles['Normal']))
    story.append(Spacer(1, 16))

    # Items table
    story.append(Paragraph('Line Items', ParagraphStyle('sh2', fontName='Helvetica-Bold',
                                                          fontSize=11, textColor=NAVY)))
    story.append(Spacer(1, 4))
    item_headers = ['#', 'Item', 'Qty', 'Unit', 'Unit Price (₹)', 'Total (₹)']
    item_data = [item_headers]
    for i, item in enumerate(po.items, 1):
        item_data.append([
            str(i), item.item_name, str(item.quantity), item.unit,
            f'{item.unit_price:,.2f}', f'{item.total_price:,.2f}'
        ])

    # Totals
    item_data.append(['', '', '', '', 'Subtotal:', f'{po.total_amount:,.2f}'])
    item_data.append(['', '', '', '', 'Tax:', f'{po.tax_amount:,.2f}'])
    item_data.append(['', '', '', '', 'Discount:', f'-{po.discount_amount:,.2f}'])
    item_data.append(['', '', '', '', 'NET TOTAL:', f'{po.net_amount:,.2f}'])

    items_t = Table(item_data, colWidths=[10*mm, 65*mm, 18*mm, 18*mm, 30*mm, 29*mm])
    items_t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -4), 0.5, MID_GREY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -5), [WHITE, LIGHT_GREY]),
        ('FONTNAME', (4, -4), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (4, -1), (-1, -1), TEAL),
        ('FONTSIZE', (4, -1), (-1, -1), 10),
        ('LINEABOVE', (4, -4), (-1, -4), 0.5, MID_GREY),
        ('ROWPADDING', (0, 0), (-1, -1), 6),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
    ]))
    story.append(items_t)
    story.append(Spacer(1, 20))

    # Terms
    if po.terms:
        story.append(Paragraph('Terms & Conditions', ParagraphStyle('sh3', fontName='Helvetica-Bold',
                                                                       fontSize=10, textColor=NAVY)))
        story.append(Paragraph(po.terms, styles['Normal']))
        story.append(Spacer(1, 12))

    # Footer
    story.append(HRFlowable(width='100%', thickness=1, color=NAVY))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f'Generated by ProcureSphere | {datetime.now().strftime("%d %b %Y %H:%M")}',
        ParagraphStyle('footer', fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


def generate_report_pdf(title, headers, rows, filters_desc=''):
    """
    Generic report PDF.
    :param title: Report title
    :param headers: List of column headers
    :param rows: List of lists (each row is a list of values)
    :param filters_desc: Description of applied filters
    :return: bytes
    """
    buffer = BytesIO()
    doc = _base_doc(buffer, title)
    styles = getSampleStyleSheet()
    story = []

    story.append(_header_table('Report', title))
    story.append(Spacer(1, 8))

    if filters_desc:
        story.append(Paragraph(f'Filters: {filters_desc}',
                                ParagraphStyle('fi', fontSize=8, textColor=colors.grey)))
    story.append(Paragraph(f'Generated: {datetime.now().strftime("%d %b %Y %H:%M")}',
                            ParagraphStyle('gen', fontSize=8, textColor=colors.grey)))
    story.append(Spacer(1, 12))

    col_count = len(headers)
    col_width = (A4[0] - 40*mm) / col_count

    data = [headers] + rows
    t = Table(data, colWidths=[col_width] * col_count, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.3, MID_GREY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_GREY]),
        ('ROWPADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width='100%', thickness=0.5, color=NAVY))
    story.append(Paragraph(
        'ProcureSphere — Enterprise Procurement System',
        ParagraphStyle('footer', fontSize=7, textColor=colors.grey, alignment=TA_CENTER)
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
