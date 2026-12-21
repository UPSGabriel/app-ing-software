from app.modules.reports.exporter import export_rows


def test_csv_export_is_utf8_with_bom() -> None:
    response = export_rows("Test", [{"nombre": "Café", "total": "1.25"}], "csv", "test")
    assert response.media_type.startswith("text/csv")
    assert response.body.startswith(bytes.fromhex("efbbbf"))


def test_xlsx_export_returns_workbook_bytes() -> None:
    response = export_rows("Test", [{"nombre": "Producto", "total": "1.25"}], "xlsx", "test")
    assert response.media_type.startswith("application/vnd.openxmlformats")
    assert response.body.startswith(b"PK")


def test_pdf_export_returns_pdf_bytes() -> None:
    response = export_rows("Test", [{"nombre": "Producto", "total": "1.25"}], "pdf", "test")
    assert response.media_type == "application/pdf"
    assert response.body.startswith(b"%PDF")

def test_pdf_export_escapes_xml_characters_and_accepts_line_breaks() -> None:
    response = export_rows(
        "Productos & precios",
        [{"nombre": "A < B\nC", "total": "1.25"}],
        "pdf",
        "test",
    )
    assert response.media_type == "application/pdf"
    assert response.body.startswith(b"%PDF")
