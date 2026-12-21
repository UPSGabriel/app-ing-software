import csv
from io import BytesIO, StringIO
from typing import Any
from xml.sax.saxutils import escape

from fastapi import Response
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle


def _cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _pdf_text(value: Any) -> str:
    return escape(_cell(value)).replace("\\n", "<br/>")


def export_rows(title: str, rows: list[dict], file_format: str, filename: str) -> Response:
    if file_format == "csv":
        output = StringIO()
        columns = list(rows[0].keys()) if rows else []
        writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _cell(value) for key, value in row.items()})
        content = output.getvalue().encode("utf-8-sig")
        return Response(content=content, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'})

    if file_format == "xlsx":
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Reporte"
        columns = list(rows[0].keys()) if rows else []
        sheet.append(columns or ["Mensaje"])
        for row in rows:
            sheet.append([_cell(row.get(column)) for column in columns])
        if not rows:
            sheet.append(["Sin registros para los filtros seleccionados."])
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for column_cells in sheet.columns:
            width = min(max(max(len(_cell(cell.value)) for cell in column_cells) + 2, 12), 40)
            sheet.column_dimensions[column_cells[0].column_letter].width = width
        output = BytesIO()
        workbook.save(output)
        return Response(content=output.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'})

    if file_format == "pdf":
        output = BytesIO()
        page = landscape(A4) if rows and len(rows[0]) > 5 else A4
        document = SimpleDocTemplate(output, pagesize=page, rightMargin=24, leftMargin=24, topMargin=28, bottomMargin=28)
        styles = getSampleStyleSheet()
        story = [Paragraph(_pdf_text(title), styles["Title"])]
        columns = list(rows[0].keys()) if rows else ["Mensaje"]
        data = [[Paragraph(_pdf_text(column), styles["BodyText"]) for column in columns]]
        if rows:
            for row in rows:
                data.append([Paragraph(_pdf_text(row.get(column)), styles["BodyText"]) for column in columns])
        else:
            data.append([Paragraph(_pdf_text("Sin registros para los filtros seleccionados."), styles["BodyText"])])
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f8")]),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)
        document.build(story)
        return Response(content=output.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'})

    raise ValueError("Formato no soportado. Utilice json, csv, xlsx o pdf.")
