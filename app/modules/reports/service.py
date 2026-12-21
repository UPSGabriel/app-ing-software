from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.money import money
from app.modules.cash.models import CashMovement, CashShift
from app.modules.catalog.models import Category, Product
from app.modules.configuration.models import GeneralParameter
from app.modules.customers.models import Customer
from app.modules.inventory.models import InventoryLot
from app.modules.sales.models import Payment, Sale, SaleDetail
from app.modules.suppliers.models import Purchase, PurchaseDetail

LOCAL_TIMEZONE = ZoneInfo("America/Guayaquil")


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def inventory(self, category_id: int | None = None, supplier_id: int | None = None, status: str = "TODOS") -> list[dict]:
        statement = (
            select(Product, Category.nombre.label("categoria"))
            .join(Category, Category.id_categoria == Product.id_categoria)
            .where(Product.activo.is_(True))
            .order_by(Product.nombre)
        )
        if category_id:
            statement = statement.where(Product.id_categoria == category_id)
        if supplier_id:
            supplier_products = (
                select(PurchaseDetail.id_producto)
                .join(Purchase, Purchase.id_compra == PurchaseDetail.id_compra)
                .where(Purchase.id_proveedor == supplier_id, PurchaseDetail.cant_recibida > 0)
            )
            statement = statement.where(Product.id_producto.in_(supplier_products))
        parameters = self.db.get(GeneralParameter, 1)
        alert_days = parameters.dias_alerta_caducidad if parameters else 15
        rows = []
        for product, category_name in self.db.execute(statement).all():
            expiring_lot = self.db.scalar(
                select(InventoryLot)
                .where(
                    InventoryLot.id_producto == product.id_producto,
                    InventoryLot.cant_actual > 0,
                    InventoryLot.fecha_caducidad.is_not(None),
                    InventoryLot.fecha_caducidad <= date.today() + timedelta(days=alert_days),
                )
                .order_by(InventoryLot.fecha_caducidad)
                .limit(1)
            )
            if status == "STOCK_BAJO" and product.stock_actual > product.stock_minimo:
                continue
            if status == "SIN_STOCK" and product.stock_actual > 0:
                continue
            if status == "POR_CADUCAR" and expiring_lot is None:
                continue
            rows.append({
                "id_producto": product.id_producto,
                "codigo_barras": product.codigo_barras,
                "producto": product.nombre,
                "categoria": category_name,
                "stock_actual": product.stock_actual,
                "stock_minimo": product.stock_minimo,
                "costo_unitario": product.costo_unit,
                "precio_venta": product.precio_venta,
                "valor_inventario": money(product.stock_actual * product.costo_unit),
                "proxima_caducidad": expiring_lot.fecha_caducidad if expiring_lot else None,
            })
        return rows

    def sales(self, start_date: date, end_date: date, category_id: int | None = None, product_id: int | None = None, user_id: int | None = None, order_by: str = "UNIDADES") -> list[dict]:
        if end_date < start_date:
            raise BusinessRuleError("La fecha final no puede ser anterior a la inicial.")
        statement = (
            select(
                Product.id_producto,
                Product.codigo_barras,
                Product.nombre,
                Category.nombre.label("categoria"),
                func.sum(SaleDetail.cantidad).label("unidades"),
                func.sum(SaleDetail.subtotal).label("ingreso_neto"),
                func.sum(SaleDetail.descuento).label("descuentos"),
                func.sum(func.round(SaleDetail.subtotal * SaleDetail.tarifa_iva / Decimal("100"), 2)).label("iva_estimado"),
                func.sum(SaleDetail.cantidad * SaleDetail.costo_unit_snapshot).label("costo_mercaderia"),
            )
            .join(SaleDetail, SaleDetail.id_producto == Product.id_producto)
            .join(Sale, Sale.id_venta == SaleDetail.id_venta)
            .join(Category, Category.id_categoria == Product.id_categoria)
            .where(
                Sale.estado == "CONFIRMADA",
                Sale.fecha_hora >= datetime.combine(start_date, time.min, tzinfo=LOCAL_TIMEZONE),
                Sale.fecha_hora <= datetime.combine(end_date, time.max, tzinfo=LOCAL_TIMEZONE),
            )
            .group_by(Product.id_producto, Product.codigo_barras, Product.nombre, Category.nombre)
        )
        if order_by == "INGRESOS":
            statement = statement.order_by(func.sum(SaleDetail.subtotal).desc())
        else:
            statement = statement.order_by(func.sum(SaleDetail.cantidad).desc())
        if category_id:
            statement = statement.where(Product.id_categoria == category_id)
        if product_id:
            statement = statement.where(Product.id_producto == product_id)
        if user_id:
            statement = statement.where(Sale.id_usuario == user_id)
        rows = []
        for row in self.db.execute(statement).all():
            revenue = money(row.ingreso_neto or 0)
            cost = money(row.costo_mercaderia or 0)
            rows.append({
                "id_producto": row.id_producto,
                "codigo_barras": row.codigo_barras,
                "producto": row.nombre,
                "categoria": row.categoria,
                "unidades_vendidas": row.unidades,
                "ingreso_neto": revenue,
                "descuentos": money(row.descuentos or 0),
                "iva_estimado": money(row.iva_estimado or 0),
                "costo_mercaderia": cost,
                "margen_bruto": money(revenue - cost),
            })
        return rows

    def cash_shift(self, shift_id: int) -> dict:
        shift = self.db.get(CashShift, shift_id)
        if shift is None:
            raise ResourceNotFoundError("Turno de caja no encontrado.")
        sales = list(self.db.scalars(select(Sale).where(Sale.id_turno == shift_id, Sale.estado.in_(("CONFIRMADA", "ANULADA"))).order_by(Sale.fecha_hora)))
        movements = list(self.db.scalars(select(CashMovement).where(CashMovement.id_turno == shift_id).order_by(CashMovement.fecha_hora)))
        payment_rows = self.db.execute(
            select(Payment.medio_pago, func.sum(Payment.monto), func.sum(Payment.vuelto))
            .join(Sale, Sale.id_venta == Payment.id_venta)
            .where(Sale.id_turno == shift_id, Sale.estado == "CONFIRMADA")
            .group_by(Payment.medio_pago)
        ).all()
        payments = [{"medio_pago": method, "monto_recibido": money(amount or 0), "vuelto": money(change or 0)} for method, amount, change in payment_rows]
        expected = {row[0]: money(row[1] or 0) for row in payment_rows}
        post_close_refunds = Decimal("0.00")
        if shift.estado == "CERRADO" and shift.fecha_cierre is not None:
            post_close_refunds = money(sum(
                (
                    movement.monto for movement in movements
                    if movement.tipo_mov == "ANULACION"
                    and movement.fecha_hora > shift.fecha_cierre
                    and movement.fecha_hora.date() == shift.fecha_cierre.date()
                ),
                Decimal("0"),
            ))
        adjusted_expected_cash = money(shift.efectivo_esperado - post_close_refunds)
        cash_difference = money((shift.efectivo_contado or 0) - adjusted_expected_cash) if shift.estado == "CERRADO" else None
        card_difference = money((shift.tarjeta_contada or 0) - expected.get("TARJETA", Decimal("0"))) if shift.estado == "CERRADO" else None
        transfer_difference = money((shift.transferencia_contada or 0) - expected.get("TRANSFERENCIA", Decimal("0"))) if shift.estado == "CERRADO" else None
        adjusted_total_difference = (
            money(cash_difference + card_difference + transfer_difference)
            if shift.estado == "CERRADO"
            else None
        )
        return {
            "turno": {
                "id_turno": shift.id_turno,
                "numero_caja": shift.numero_caja,
                "id_usuario": shift.id_usuario,
                "fecha_apertura": shift.fecha_apertura,
                "fecha_cierre": shift.fecha_cierre,
                "fondo_inicial": shift.fondo_inicial,
                "efectivo_esperado": shift.efectivo_esperado,
                "reversiones_efectivo_posteriores": post_close_refunds,
                "efectivo_esperado_ajustado": adjusted_expected_cash,
                "efectivo_contado": shift.efectivo_contado,
                "tarjeta_esperada": expected.get("TARJETA", Decimal("0.00")),
                "tarjeta_contada": shift.tarjeta_contada,
                "transferencia_esperada": expected.get("TRANSFERENCIA", Decimal("0.00")),
                "transferencia_contada": shift.transferencia_contada,
                "diferencia_efectivo": cash_difference,
                "diferencia_tarjeta": card_difference,
                "diferencia_transferencia": transfer_difference,
                "diferencia_total": adjusted_total_difference,
                "diferencia_total_al_cierre": shift.diferencia,
                "diferencia_total_ajustada": adjusted_total_difference,
                "estado": shift.estado,
            },
            "pagos": payments,
            "movimientos": [{"tipo": m.tipo_mov, "monto": m.monto, "concepto": m.concepto, "fecha_hora": m.fecha_hora} for m in movements],
            "comprobantes": [{"ticket": s.num_secuencial, "fecha_hora": s.fecha_hora, "total": s.total_pagar, "estado": s.estado} for s in sales],
        }

    def frequent_customers(self, start_date: date, end_date: date, limit: int = 20, category_id: int | None = None, order_by: str = "COMPRAS") -> list[dict]:
        if end_date < start_date:
            raise BusinessRuleError("La fecha final no puede ser anterior a la inicial.")
        statement = (
            select(
                Customer.id_cliente,
                Customer.identificacion,
                Customer.nombres_razon_social,
                func.count(func.distinct(Sale.id_venta)).label("numero_compras"),
                func.sum(Sale.total_pagar).label("gasto_acumulado"),
                func.avg(Sale.total_pagar).label("ticket_promedio"),
            )
            .join(Sale, Sale.id_cliente == Customer.id_cliente)
            .where(
                Customer.consumidor_final.is_(False),
                Sale.estado == "CONFIRMADA",
                Sale.fecha_hora >= datetime.combine(start_date, time.min, tzinfo=LOCAL_TIMEZONE),
                Sale.fecha_hora <= datetime.combine(end_date, time.max, tzinfo=LOCAL_TIMEZONE),
            )
            .group_by(Customer.id_cliente, Customer.identificacion, Customer.nombres_razon_social)
        )
        if category_id:
            statement = statement.where(
                exists(
                    select(1)
                    .select_from(SaleDetail)
                    .join(Product, Product.id_producto == SaleDetail.id_producto)
                    .where(SaleDetail.id_venta == Sale.id_venta, Product.id_categoria == category_id)
                )
            )
        if order_by == "MONTO":
            statement = statement.order_by(func.sum(Sale.total_pagar).desc())
        else:
            statement = statement.order_by(func.count(func.distinct(Sale.id_venta)).desc())
        rows = self.db.execute(statement.limit(limit)).all()
        result = []
        for row in rows:
            preferred_category = self.db.scalar(
                select(Category.nombre)
                .select_from(SaleDetail)
                .join(Product, Product.id_producto == SaleDetail.id_producto)
                .join(Sale, Sale.id_venta == SaleDetail.id_venta)
                .join(Category, Category.id_categoria == Product.id_categoria)
                .where(
                    Sale.id_cliente == row.id_cliente,
                    Sale.estado == "CONFIRMADA",
                    Sale.fecha_hora >= datetime.combine(start_date, time.min, tzinfo=LOCAL_TIMEZONE),
                    Sale.fecha_hora <= datetime.combine(end_date, time.max, tzinfo=LOCAL_TIMEZONE),
                )
                .group_by(Category.id_categoria, Category.nombre)
                .order_by(func.sum(SaleDetail.cantidad).desc())
                .limit(1)
            )
            result.append({
                "id_cliente": row.id_cliente,
                "identificacion": row.identificacion,
                "cliente": row.nombres_razon_social,
                "numero_compras": row.numero_compras,
                "gasto_acumulado": money(row.gasto_acumulado or 0),
                "ticket_promedio": money(row.ticket_promedio or 0),
                "categoria_preferida": preferred_category,
            })
        return result
