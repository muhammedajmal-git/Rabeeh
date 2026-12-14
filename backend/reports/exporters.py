"""Excel (.xlsx) and PDF (.pdf) report exporters using Django ORM settings."""
from datetime import datetime
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from config.utils import format_inr
from settings_app.models import ApplicationSetting, BusinessSetting


def _format_cell(val, fmt):
    if val is None or val == '':
        return '—'
    if fmt == 'currency':
        return format_inr(val)
    if fmt == 'integer':
        return f'{int(val):,}'
    if fmt == 'number':
        num = float(val)
        return str(int(num)) if num == int(num) else f'{num:g}'
    if fmt == 'datetime':
        try:
            dt = datetime.fromisoformat(str(val).replace('Z', '+00:00'))
            return dt.strftime('%d/%m/%Y %H:%M')
        except Exception:
            return str(val)
    return str(val)


def _get_business_title():
    biz = BusinessSetting.objects.filter(key='default').first()
    if biz and biz.business_name:
        return biz.business_name
    app_cfg = ApplicationSetting.objects.filter(key='default').first()
    return app_cfg.application_name if app_cfg else 'Rabeeh'


def export_report_excel(report_data):
    """Generate styled Excel workbook bytes from report dataset."""
    wb = Workbook()
    ws = wb.active
    ws.title = report_data['title'][:31]

    biz_name = _get_business_title()
    ws.append([biz_name])
    ws['A1'].font = Font(size=14, bold=True, color='0F172A')

    ws.append([report_data['title']])
    ws['A2'].font = Font(size=11, bold=True, color='1E3A8A')
    ws.append([f'Generated: {datetime.now().strftime("%d/%m/%Y %H:%M")}'])
    ws.append([])

    columns = report_data['columns']
    headers = [c['label'] for c in columns]
    ws.append(headers)
    header_row_idx = ws.max_row

    header_fill = PatternFill(start_color='1E3A8A', end_color='1E3A8A', fill_type='solid')
    header_font = Font(bold=True, color='FFFFFF')
    for col_idx in range(1, len(columns) + 1):
        cell = ws.cell(row=header_row_idx, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(
            horizontal='right' if columns[col_idx - 1].get('align') == 'right' else 'left',
            vertical='center',
        )

    for row in report_data['rows']:
        row_vals = []
        for col in columns:
            raw = row.get(col['key'])
            fmt = col.get('format', 'text')
            if fmt in ('currency', 'number', 'integer') and isinstance(raw, (int, float)):
                row_vals.append(raw)
            else:
                row_vals.append(_format_cell(raw, fmt))
        ws.append(row_vals)
        current_r = ws.max_row
        for c_idx, col in enumerate(columns, start=1):
            c = ws.cell(row=current_r, column=c_idx)
            if col.get('format') == 'currency':
                c.number_format = '#,##0.00'
            c.alignment = Alignment(
                horizontal='right' if col.get('align') == 'right' else 'left'
            )

    if report_data.get('summary'):
        ws.append([])
        ws.append(['Summary'])
        ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        for s in report_data['summary']:
            ws.append([s['label'], _format_cell(s['value'], s.get('format', 'text'))])

    for col_idx, col in enumerate(columns, start=1):
        max_len = len(col['label']) + 4
        for r in range(header_row_idx + 1, ws.max_row + 1):
            val = ws.cell(row=r, column=col_idx).value
            if val is not None:
                max_len = max(max_len, len(str(val)) + 3)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len, 42)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def export_report_pdf(report_data):
    """Generate clean A4 PDF report bytes using ReportLab."""
    buf = BytesIO()
    columns = report_data['columns']
    page_size = landscape(A4) if len(columns) > 6 else A4
    doc = SimpleDocTemplate(
        buf,
        pagesize=page_size,
        leftMargin=28,
        rightMargin=28,
        topMargin=28,
        bottomMargin=28,
    )

    styles = getSampleStyleSheet()
    elements = []

    biz_name = _get_business_title()
    elements.append(Paragraph(f'<b>{biz_name}</b>', styles['Heading2']))
    elements.append(Paragraph(f'<b>{report_data["title"]}</b>', styles['Title']))
    elements.append(
        Paragraph(
            f'Generated on {datetime.now().strftime("%d/%m/%Y %H:%M")}',
            styles['Normal'],
        )
    )
    elements.append(Spacer(1, 12))

    if report_data.get('summary'):
        summary_text = '  |  '.join(
            f'<b>{s["label"]}:</b> {_format_cell(s["value"], s.get("format", "text"))}'
            for s in report_data['summary']
        )
        elements.append(Paragraph(summary_text, styles['Normal']))
        elements.append(Spacer(1, 10))

    table_data = [[c['label'] for c in columns]]
    for row in report_data['rows']:
        table_data.append([_format_cell(row.get(c['key']), c.get('format', 'text')) for c in columns])

    if len(table_data) == 1:
        table_data.append(['No matching records found.'] + [''] * (len(columns) - 1))

    table = Table(table_data, repeatRows=1)
    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8.5),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 7),
        ('TOPPADDING', (0, 0), (-1, 0), 7),
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
    ]
    for idx, col in enumerate(columns):
        align = 'RIGHT' if col.get('align') == 'right' else 'LEFT'
        style_cmds.append(('ALIGN', (idx, 0), (idx, -1), align))

    table.setStyle(TableStyle(style_cmds))
    elements.append(table)

    doc.build(elements)
    buf.seek(0)
    return buf.getvalue()
