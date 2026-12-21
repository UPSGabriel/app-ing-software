from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError
from app.core.security import hash_password
from app.modules.cash.models import CashShift
from app.modules.catalog.models import Category, Product
from app.modules.configuration.audit_service import AuditService
from app.modules.configuration.auth_service import AuthenticationService
from app.modules.configuration.models import GeneralParameter, Role, User
from app.modules.customers.models import Customer
from app.modules.inventory.models import InventoryLot, InventoryMovement
from app.modules.inventory.schemas import InventoryLabelBatchCreate
from app.modules.inventory.service import InventoryService
from app.modules.sales.models import Payment, Sale
from app.modules.sales.schemas import PaymentCreate, SaleConfirm, SaleCreate, SaleItemCreate, SaleSuspend
from app.modules.sales.service import SalesService
from app.modules.suppliers.models import Supplier
from app.modules.suppliers.schemas import PurchaseCreate, PurchaseItemCreate, ReceiveItem, ReceivePurchase
from app.modules.suppliers.service import PurchaseService


def _seed_user(db, role_name: str = "ADMINISTRADOR") -> User:
    suffix = uuid4().hex[:8]
    role = Role(nombre=f"{role_name}_{suffix}", permisos_json={"permissions": []}, activo=True)
    db.add(role)
    db.flush()
    user = User(
        id_rol=role.id_rol,
        cedula=f"99{suffix}",
        nombres="Usuario de prueba",
        username=f"test_{suffix}",
        password_hash="hash-de-prueba",
        activo=True,
    )
    db.add(user)
    db.flush()
    return user


def _seed_catalog(db, *, stock: Decimal = Decimal("0.000"), perishable: bool = False) -> Product:
    suffix = uuid4().hex[:8]
    category = Category(nombre=f"Categoria {suffix}", activo=True)
    db.add(category)
    db.flush()
    product = Product(
        id_categoria=category.id_categoria,
        codigo_barras=f"TEST-{suffix}",
        nombre=f"Producto {suffix}",
        unidad_medida="unidad",
        costo_unit=Decimal("0.5000"),
        precio_venta=Decimal("2.00"),
        tarifa_iva=Decimal("0.00"),
        stock_actual=stock,
        stock_minimo=Decimal("1.000"),
        es_perecible=perishable,
        activo=True,
    )
    db.add(product)
    db.flush()
    return product


def _seed_parameters_and_consumer(db) -> Customer:
    db.add(GeneralParameter(
        id_parametro=1,
        nombre_comercial="Minimercado de prueba",
        tasa_iva=Decimal("15.00"),
        max_desc_cajero=Decimal("5.00"),
        dias_alerta_caducidad=15,
        secuencial_ticket=1,
    ))
    consumer = Customer(
        tipo_doc="CONSUMIDOR_FINAL",
        identificacion=f"CF-{uuid4().hex[:12]}",
        nombres_razon_social="CONSUMIDOR FINAL",
        consumidor_final=True,
    )
    db.add(consumer)
    db.flush()
    return consumer


def test_purchase_partial_receipt_updates_stock_cost_and_can_be_cancelled(db_session) -> None:
    db = db_session
    user = _seed_user(db)
    product = _seed_catalog(db, stock=Decimal("0.000"))
    supplier = Supplier(
        ruc=f"179{uuid4().int % 10**7:07d}001",
        razon_social="Proveedor de prueba",
        activo=True,
    )
    db.add(supplier)
    db.commit()

    service = PurchaseService(db)
    created = service.create(
        PurchaseCreate(
            id_proveedor=supplier.id_proveedor,
            numero_factura="FAC-PRUEBA-01",
            fecha_compra=date.today(),
            detalles=[
                PurchaseItemCreate(
                    id_producto=product.id_producto,
                    cant_pedida=Decimal("5.000"),
                    costo_unit=Decimal("1.2500"),
                )
            ],
        ),
        user.id_usuario,
    )
    detail_id = created["detalles"][0]["id_det_compra"]

    received = service.receive(
        created["id_compra"],
        ReceivePurchase(items=[
            ReceiveItem(
                id_det_compra=detail_id,
                cantidad_recibida=Decimal("2.000"),
                numero_lote="LOTE-PRUEBA-01",
                ubicacion="BODEGA",
            )
        ]),
        user.id_usuario,
    )

    db.refresh(product)
    assert received["estado"] == "RECIBIDA_PARCIAL"
    assert product.stock_actual == Decimal("2.000")
    assert product.costo_unit == Decimal("1.2500")
    movement = db.query(InventoryMovement).filter_by(id_producto=product.id_producto).one()
    assert movement.tipo_mov == "ENTRADA_COMPRA"
    assert movement.stock_nuevo == Decimal("2.000")
    received_labels = InventoryService(db).label_batch(
        InventoryLabelBatchCreate(purchase_id=created["id_compra"], copies_per_product=2)
    )
    assert len(received_labels) == 1
    assert received_labels[0]["copias"] == 2

    cancelled = service.cancel(created["id_compra"], "El proveedor no entregará el saldo.", user.id_usuario)
    db.refresh(product)
    assert cancelled["estado"] == "ANULADA"
    assert product.stock_actual == Decimal("2.000")
    assert service.list(status="ANULADA", document="PRUEBA-01")
    with pytest.raises(BusinessRuleError):
        service.receive(
            created["id_compra"],
            ReceivePurchase(items=[
                ReceiveItem(
                    id_det_compra=detail_id,
                    cantidad_recibida=Decimal("1.000"),
                    numero_lote="LOTE-PRUEBA-02",
                )
            ]),
            user.id_usuario,
        )


def test_purchase_rejects_duplicate_supplier_document_even_with_spaces(db_session) -> None:
    db = db_session
    user = _seed_user(db)
    product = _seed_catalog(db)
    supplier = Supplier(
        ruc=f"179{uuid4().int % 10**9:09d}001",
        razon_social="Proveedor único",
        activo=True,
    )
    db.add(supplier)
    db.commit()
    service = PurchaseService(db)

    payload = PurchaseCreate(
        id_proveedor=supplier.id_proveedor,
        numero_factura="FAC-UNICA",
        fecha_compra=date.today(),
        detalles=[PurchaseItemCreate(
            id_producto=product.id_producto,
            cant_pedida=Decimal("1.000"),
            costo_unit=Decimal("0.5000"),
        )],
    )
    service.create(payload, user.id_usuario)
    duplicate = payload.model_copy(update={"numero_factura": " FAC-UNICA "})
    with pytest.raises(BusinessRuleError):
        service.create(duplicate, user.id_usuario)


def test_sale_suspend_resume_confirm_uses_fefo_and_updates_cash_atomically(db_session) -> None:
    db = db_session
    user = _seed_user(db, "CAJERO")
    consumer = _seed_parameters_and_consumer(db)
    product = _seed_catalog(db, stock=Decimal("5.000"))
    db.add(CashShift(
        id_usuario=user.id_usuario,
        numero_caja=1,
        fondo_inicial=Decimal("10.00"),
        efectivo_esperado=Decimal("10.00"),
        estado="ABIERTO",
    ))
    early_lot = InventoryLot(
        id_producto=product.id_producto,
        numero_lote="FEFO-01",
        fecha_caducidad=date.today() + timedelta(days=3),
        cant_actual=Decimal("2.000"),
        ubicacion="BODEGA",
    )
    later_lot = InventoryLot(
        id_producto=product.id_producto,
        numero_lote="FEFO-02",
        fecha_caducidad=date.today() + timedelta(days=10),
        cant_actual=Decimal("3.000"),
        ubicacion="PERCHA",
    )
    db.add_all([early_lot, later_lot])
    db.commit()

    service = SalesService(db)
    draft = service.create(
        SaleCreate(items=[SaleItemCreate(id_producto=product.id_producto, cantidad=Decimal("3.000"))]),
        user.id_usuario,
    )
    suspended = service.suspend(draft["id_venta"], SaleSuspend(nota="Cliente vuelve"), user.id_usuario)
    assert suspended["estado"] == "EN_ESPERA"
    db.refresh(product)
    assert product.stock_actual == Decimal("5.000")

    resumed = service.resume(draft["id_venta"], user.id_usuario)
    assert resumed["estado"] == "BORRADOR"
    confirmed = service.confirm(
        draft["id_venta"],
        SaleConfirm(pagos=[PaymentCreate(medio_pago="EFECTIVO", monto=Decimal("10.00"))]),
        user.id_usuario,
    )

    db.refresh(product)
    db.refresh(early_lot)
    db.refresh(later_lot)
    shift = db.query(CashShift).filter_by(id_usuario=user.id_usuario).one()
    assert confirmed["estado"] == "CONFIRMADA"
    assert confirmed["total_pagar"] == Decimal("6.00")
    assert confirmed["pagos"][0]["vuelto"] == Decimal("4.00")
    assert product.stock_actual == Decimal("2.000")
    assert early_lot.cant_actual == Decimal("0.000")
    assert later_lot.cant_actual == Decimal("2.000")
    assert shift.efectivo_esperado == Decimal("16.00")
    ticket = service.ticket(draft["id_venta"], copy=True, user_id=user.id_usuario)
    assert ticket["leyenda"] == "COPIA"
    assert ticket["cliente"] == consumer.nombres_razon_social

def test_batch_labels_can_be_selected_by_product_or_category(db_session) -> None:
    db = db_session
    product = _seed_catalog(db)
    product.tarifa_iva = Decimal("15.00")
    db.commit()

    service = InventoryService(db)
    by_product = service.label_batch(
        InventoryLabelBatchCreate(product_ids=[product.id_producto], copies_per_product=3)
    )
    by_category = service.label_batch(
        InventoryLabelBatchCreate(category_id=product.id_categoria)
    )

    assert len(by_product) == 1
    assert by_product[0]["copias"] == 3
    assert by_product[0]["precio_final"] == Decimal("2.30")
    assert by_category[0]["codigo_barras"] == product.codigo_barras

def test_authentication_locks_account_after_five_failed_attempts(db_session) -> None:
    db = db_session
    user = _seed_user(db)
    user.password_hash = hash_password("Correct-Horse-42!")
    db.commit()
    service = AuthenticationService(db)

    for _ in range(5):
        with pytest.raises(HTTPException) as error:
            service.login(user.username, "incorrect-password")
        assert error.value.status_code == 401

    db.refresh(user)
    assert user.bloqueado_hasta is not None
    with pytest.raises(HTTPException) as blocked:
        service.login(user.username, "Correct-Horse-42!")
    assert blocked.value.status_code == 423


def test_sale_confirmation_failure_does_not_write_payment_or_consume_stock(db_session) -> None:
    db = db_session
    user = _seed_user(db, "CAJERO")
    _seed_parameters_and_consumer(db)
    product = _seed_catalog(db, stock=Decimal("5.000"))
    db.add(CashShift(
        id_usuario=user.id_usuario,
        numero_caja=1,
        fondo_inicial=Decimal("10.00"),
        efectivo_esperado=Decimal("10.00"),
        estado="ABIERTO",
    ))
    lot = InventoryLot(
        id_producto=product.id_producto,
        numero_lote="ROLLBACK-01",
        fecha_caducidad=date.today() + timedelta(days=5),
        cant_actual=Decimal("5.000"),
        ubicacion="BODEGA",
    )
    db.add(lot)
    db.commit()

    service = SalesService(db)
    draft = service.create(
        SaleCreate(items=[SaleItemCreate(id_producto=product.id_producto, cantidad=Decimal("3.000"))]),
        user.id_usuario,
    )
    product.stock_actual = Decimal("0.000")
    lot.cant_actual = Decimal("0.000")
    db.commit()

    with pytest.raises(BusinessRuleError):
        service.confirm(
            draft["id_venta"],
            SaleConfirm(pagos=[PaymentCreate(medio_pago="EFECTIVO", monto=Decimal("10.00"))]),
            user.id_usuario,
        )
    db.rollback()

    db.refresh(product)
    db.refresh(lot)
    sale = db.get(Sale, draft["id_venta"])
    shift = db.query(CashShift).filter_by(id_usuario=user.id_usuario).one()
    assert sale.estado == "BORRADOR"
    assert product.stock_actual == Decimal("0.000")
    assert lot.cant_actual == Decimal("0.000")
    assert db.query(Payment).filter_by(id_venta=draft["id_venta"]).count() == 0
    assert shift.efectivo_esperado == Decimal("10.00")
    assert db.query(InventoryMovement).filter_by(tipo_mov="SALIDA_VENTA").count() == 0

def test_audit_history_decodes_values_and_filters_by_entity(db_session) -> None:
    db = db_session
    user = _seed_user(db)
    record_audit(
        db,
        user_id=user.id_usuario,
        entity="PRODUCTO",
        action="ACTUALIZAR_PRECIO",
        old_value={"precio": "1.00"},
        new_value={"precio": "1.25"},
        reason="Actualización autorizada",
    )
    record_audit(
        db,
        user_id=user.id_usuario,
        entity="CLIENTE",
        action="CREAR",
        new_value={"identificacion": "TEST"},
    )
    db.commit()

    rows = AuditService(db).list(entity="PRODUCTO", action="PRECIO", user_id=user.id_usuario)

    assert len(rows) == 1
    assert rows[0]["username"] == user.username
    assert rows[0]["valor_anterior"] == {"precio": "1.00"}
    assert rows[0]["valor_nuevo"] == {"precio": "1.25"}
    assert rows[0]["motivo"] == "Actualización autorizada"
