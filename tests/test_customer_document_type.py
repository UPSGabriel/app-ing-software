from app.modules.customers.models import Customer


def test_consumer_final_document_type_fits_customer_column() -> None:
    value = "CONSUMIDOR_FINAL"
    column_length = Customer.__table__.c.tipo_doc.type.length

    assert len(value) == 16
    assert column_length is not None
    assert column_length >= len(value)
