"""
Excel generation utilities using openpyxl.
"""
from io import BytesIO
from datetime import datetime
import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter


NAVY_HEX = '0F2A4A'
TEAL_HEX = '1E88E5'
LIGHT_HEX = 'F5F7FA'
WHITE_HEX = 'FFFFFF'
GREY_HEX = 'DEE2E6'


def _header_style():
    return Font(name='Calibri', bold=True, color=WHITE_HEX, size=11)


def _header_fill():
    return PatternFill(start_color=NAVY_HEX, end_color=NAVY_HEX, fill_type='solid')


def _alt_fill():
    return PatternFill(start_color=LIGHT_HEX, end_color=LIGHT_HEX, fill_type='solid')


def _border():
    thin = Side(style='thin', color=GREY_HEX)
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def generate_report_excel(title, headers, rows, sheet_name='Report'):
    """
    Generic report Excel.
    :param title: Workbook title string
    :param headers: List of column header strings
    :param rows: List of lists (row values)
    :param sheet_name: Worksheet name
    :return: bytes
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]  # Excel max 31 chars

    # Title row
    ws.merge_cells(f'A1:{get_column_letter(len(headers))}1')
    title_cell = ws['A1']
    title_cell.value = f'ProcureSphere — {title}'
    title_cell.font = Font(name='Calibri', bold=True, size=14, color=WHITE_HEX)
    title_cell.fill = PatternFill(start_color=NAVY_HEX, end_color=NAVY_HEX, fill_type='solid')
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 30

    # Generated on
    ws.merge_cells(f'A2:{get_column_letter(len(headers))}2')
    gen_cell = ws['A2']
    gen_cell.value = f'Generated: {datetime.now().strftime("%d %b %Y %H:%M")}'
    gen_cell.font = Font(name='Calibri', size=9, color='888888')
    gen_cell.alignment = Alignment(horizontal='center')

    # Header row
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=header)
        cell.font = _header_style()
        cell.fill = _header_fill()
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = _border()
    ws.row_dimensions[4].height = 20

    # Data rows
    for row_idx, row in enumerate(rows, 5):
        for col_idx, val in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name='Calibri', size=10)
            cell.alignment = Alignment(vertical='center', wrap_text=True)
            cell.border = _border()
            if row_idx % 2 == 0:
                cell.fill = _alt_fill()

    # Auto-fit columns
    for col_idx, header in enumerate(headers, 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(len(str(header)), max((len(str(row[col_idx - 1])) for row in rows), default=0))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)

    # Freeze header
    ws.freeze_panes = 'A5'

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()


def generate_po_excel(po):
    """Generate PO Excel workbook."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Purchase Order'

    # Header
    ws.merge_cells('A1:F1')
    ws['A1'] = f'ProcureSphere — Purchase Order {po.po_number}'
    ws['A1'].font = Font(bold=True, size=14, color=WHITE_HEX)
    ws['A1'].fill = PatternFill(start_color=NAVY_HEX, end_color=NAVY_HEX, fill_type='solid')
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 32

    # PO details
    details = [
        ('PO Number', po.po_number), ('Date', str(po.created_at.date())),
        ('Status', po.status), ('Delivery Date', str(po.delivery_date) if po.delivery_date else 'TBD'),
        ('Supplier', po.supplier.company_name), ('Officer', po.officer.full_name),
    ]
    row = 3
    for label, val in details:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True, color=NAVY_HEX)
        ws.cell(row=row, column=2, value=val)
        row += 1

    # Items header
    row += 1
    headers = ['#', 'Item', 'Qty', 'Unit', 'Unit Price', 'Total']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = _header_style()
        cell.fill = _header_fill()
        cell.alignment = Alignment(horizontal='center')
    row += 1

    for i, item in enumerate(po.items, 1):
        ws.cell(row=row, column=1, value=i)
        ws.cell(row=row, column=2, value=item.item_name)
        ws.cell(row=row, column=3, value=item.quantity)
        ws.cell(row=row, column=4, value=item.unit)
        ws.cell(row=row, column=5, value=item.unit_price)
        ws.cell(row=row, column=6, value=item.total_price)
        if row % 2 == 0:
            for c in range(1, 7):
                ws.cell(row=row, column=c).fill = _alt_fill()
        row += 1

    # Totals
    row += 1
    ws.cell(row=row, column=5, value='Subtotal').font = Font(bold=True)
    ws.cell(row=row, column=6, value=po.total_amount)
    row += 1
    ws.cell(row=row, column=5, value='Tax').font = Font(bold=True)
    ws.cell(row=row, column=6, value=po.tax_amount)
    row += 1
    ws.cell(row=row, column=5, value='Discount').font = Font(bold=True)
    ws.cell(row=row, column=6, value=-po.discount_amount)
    row += 1
    ws.cell(row=row, column=5, value='NET TOTAL').font = Font(bold=True, color=TEAL_HEX)
    ws.cell(row=row, column=6, value=po.net_amount).font = Font(bold=True, color=TEAL_HEX)

    for col in range(1, 7):
        ws.column_dimensions[get_column_letter(col)].width = [8, 40, 10, 12, 15, 15][col - 1]

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()
