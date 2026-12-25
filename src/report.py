"""Downloadable Excel report with formulas and native Excel charts."""
import io

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill

from . import analytics as A
from .data_manager import append_frame


def _header(ws, labels):
    ws.append(labels)
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="312E81")


def build(view, family_view, title) -> bytes:
    """view: filtered rows. family_view: same rows without internal transfers (for totals)."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Dashboard"
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=16, color="312E81")
    ws.append([])

    data = family_view.sort_values("Date")
    d = wb.create_sheet("Data")
    append_frame(d, data)
    last = max(len(data) + 1, 2)
    types, cats, amounts = (f"Data!${c}$2:${c}${last}" for c in "DEG")

    _header(ws, ["Metric", "Value"])
    ws.append(["Total income", f'=SUMIFS({amounts},{types},"Income")'])
    ws.append(["Total expense", f'=SUMIFS({amounts},{types},"Expense")'])
    ws.append(["Net savings", "=B4-B5"])
    ws.append(["Savings rate", "=IFERROR(B6/B4,0)"])
    for row in (4, 5, 6):
        ws[f"B{row}"].number_format = "#,##0"
    ws["B7"].number_format = "0.0%"
    ws.append([])

    for typ, heading in (("Expense", "Expense category"), ("Income", "Income source")):
        names = A.by_category(data, typ).index
        if not len(names):
            continue
        _header(ws, [heading, "Amount"])
        top = ws.max_row
        for name in names:
            ws.append([name, f'=SUMIFS({amounts},{types},"{typ}",{cats},A{ws.max_row + 1})'])
            ws.cell(ws.max_row, 2).number_format = "#,##0"
        chart = BarChart()
        chart.type, chart.title, chart.legend = "bar", heading, None
        chart.add_data(Reference(ws, min_col=2, min_row=top, max_row=ws.max_row), titles_from_data=True)
        chart.set_categories(Reference(ws, min_col=1, min_row=top + 1, max_row=ws.max_row))
        chart.height, chart.width = 8, 17
        chart.x_axis.delete = chart.y_axis.delete = False
        ws.add_chart(chart, "D3" if typ == "Expense" else "D21")
        ws.append([])

    append_frame(wb.create_sheet("All filtered rows"), view.sort_values("Date"))
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 18
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
