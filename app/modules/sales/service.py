from datetime import date
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.money import money, quantity
from app.core.quantities import validate_quantity_for_unit
from app.core.security import verify_password
from app.modules.cash.models import CashMovement, CashShift
from app.modules.catalog.models import Product
from app.modules.configuration.models import GeneralParameter, Role, User
from app.modules.customers.models import Customer
from app.modules.inventory.models import InventoryLot, InventoryMovement
from app.modules.sales.models import Payment, Promotion, Sale, SaleDetail
from app.modules.sales.repository import SalesRepository
from app.modules.sales.schemas import PromotionCreate, SaleConfirm, SaleCreate, SaleSuspend, SaleVoid


class PromotionService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Promotion]:
        return list(self.db.scalars(select(Promotion).order_by(Promotion.fecha_inicio.desc())))

    def create(self, data: PromotionCreate, actor_id: int) -> Promotion:
        if data.fecha_fin < data.fecha_inicio:
            raise BusinessRuleError("La fecha final de la promoción debe ser igual o posterior a la inicial.")
        if data.tipo in {"PORCENTAJE", "COMBO"} and data.valor_descuento > 100:
            raise BusinessRuleError("El descuento porcentual no puede superar el 100%.")
        product_ids = [item.id_producto for item in data.productos]
        if len(product_ids) != len(set(product_ids)):
            raise BusinessRuleError("No repita productos dentro de una misma promoción.")
        for item in data.productos:
            product = self.db.get(Product, item.id_producto)
            if product is None or not product.activo:
                raise BusinessRuleError(f"El producto {item.id_producto} no existe o está inactivo.")
            if data.tipo in {"2X1", "3X2"} and product.unidad_medida != "unidad":
                raise BusinessRuleError("Las promociones 2X1 y 3X2 solo se permiten para productos por unidad.")
        promotion = Promotion(
            nombre=data.nombre.strip(),
            tipo=data.tipo,
            valor_descuento=data.valor_descuento,
            fecha_inicio=data.fecha_inicio,
            fecha_fin=data.fecha_fin,
            activa=True,
        )
        self.db.add(promotion)
        self.db.flush()
        from app.modules.sales.models import PromotionProduct
        for item in data.productos:
            self.db.add(PromotionProduct(id_promocion=promotion.id_promocion, id_producto=item.id_producto, cant_minima=item.cant_minima))
        record_audit(db=self.db, user_id=actor_id, entity="PROMOCION", action="CREAR", new_value={"id_promocion": promotion.id_promocion, "nombre": promotion.nombre, "tipo": promotion.tipo})
        self.db.commit()
        self.db.refresh(promotion)
        return promotion


class SalesService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = SalesRepository(db)

    def _can_view_all_sales(self, user_id: int) -> bool:
        user = self.db.get(User, user_id)
        if user is None:
            return False
        role = self.db.get(Role, user.id_rol)
        return role is not None and role.nombre in {"ADMINISTRADOR", "CONTADOR"}

    def _ensure_sale_access(self, sale: Sale, user_id: int) -> None:
        if sale.id_usuario != user_id and not self._can_view_all_sales(user_id):
            raise ResourceNotFoundError("Venta no encontrada.")

    def _authorize_manual_discount(self, pct: Decimal, username: str | None, password: str | None) -> bool:
        params = self.db.get(GeneralParameter, 1)
        max_pct = params.max_desc_cajero if params else Decimal("5.00")
        if pct <= max_pct:
            return False
        if not username or not password:
            raise BusinessRuleError(f"El descuento supera el máximo de {max_pct}%. Se requiere autorización de Administrador.")
        admin = self.db.scalar(select(User).where(User.username == username.strip().lower()))
        if admin is None or not admin.activo or not verify_password(password, admin.password_hash):
            raise BusinessRuleError("Las credenciales de autorización no son válidas.")
        role = self.db.get(Role, admin.id_rol)
        if role is None or not role.activo or role.nombre != "ADMINISTRADOR":
            raise BusinessRuleError("Solo un Administrador puede autorizar este descuento.")
        return True

    def _serialize(self, sale: Sale) -> dict:
        details = []
        for detail in self.repo.details(sale.id_venta):
            product = self.db.get(Product, detail.id_producto)
            details.append({
                "id_det_venta": detail.id_det_venta,
                "id_producto": detail.id_producto,
                "codigo_barras": product.codigo_barras if product else "",
                "nombre_producto": product.nombre if product else "",
                "cantidad": detail.cantidad,
                "precio_unit": detail.precio_unit,
                "descuento": detail.descuento,
                "subtotal": detail.subtotal,
                "tarifa_iva": detail.tarifa_iva,
            })
        payments = [{
            "id_pago": payment.id_pago,
            "medio_pago": payment.medio_pago,
            "monto": payment.monto,
            "vuelto": payment.vuelto,
            "referencia": payment.referencia,
        } for payment in self.repo.payments(sale.id_venta)]
        return {
            "id_venta": sale.id_venta,
            "id_turno": sale.id_turno,
            "id_usuario": sale.id_usuario,
            "id_cliente": sale.id_cliente,
            "num_secuencial": sale.num_secuencial,
            "fecha_hora": sale.fecha_hora,
            "subtotal_0": sale.subtotal_0,
            "subtotal_iva": sale.subtotal_iva,
            "total_iva": sale.total_iva,
            "total_pagar": sale.total_pagar,
            "descuento_manual": sale.descuento_manual,
            "estado": sale.estado,
            "nota_espera": sale.nota_espera,
            "detalles": details,
            "pagos": payments,
        }

    def ticket(self, sale_id: int, copy: bool = False, user_id: int | None = None) -> dict:
        sale = self.repo.get(sale_id)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if user_id is not None:
            self._ensure_sale_access(sale, user_id)
        if sale.estado not in {"CONFIRMADA", "ANULADA"}:
            raise BusinessRuleError("Solo se puede emitir ticket de una venta confirmada o anulada.")
        params = self.db.get(GeneralParameter, 1)
        customer = self.db.get(Customer, sale.id_cliente)
        cashier = self.db.get(User, sale.id_usuario)
        data = self._serialize(sale)
        return {
            "negocio": params.nombre_comercial if params else "Minimercado",
            "ruc": params.ruc_local if params else None,
            "direccion": params.direccion_local if params else None,
            "telefono": params.telefono_local if params else None,
            "mensaje_pie": params.mensaje_pie_ticket if params else None,
            "ticket": sale.num_secuencial,
            "leyenda": "COPIA" if copy else None,
            "estado": sale.estado,
            "fecha_hora": sale.fecha_hora,
            "cajero": cashier.nombres if cashier else "",
            "cliente": customer.nombres_razon_social if customer else "CONSUMIDOR FINAL",
            "identificacion_cliente": customer.identificacion if customer else "",
            "detalles": data["detalles"],
            "subtotal_0": sale.subtotal_0,
            "subtotal_iva": sale.subtotal_iva,
            "iva": sale.total_iva,
            "descuento": sale.descuento_manual,
            "total": sale.total_pagar,
            "pagos": data["pagos"],
        }

    def create(self, data: SaleCreate, user_id: int) -> dict:
        shift = self.db.scalar(select(CashShift).where(CashShift.id_usuario == user_id, CashShift.estado == "ABIERTO").with_for_update())
        if shift is None:
            raise BusinessRuleError("Debe abrir un turno de caja antes de registrar una venta.")
        client_id = data.id_cliente
        if client_id is None:
            consumer = self.db.scalar(select(Customer).where(Customer.consumidor_final.is_(True)))
            if consumer is None:
                raise BusinessRuleError("No existe el registro Consumidor Final. Ejecute el proceso inicial de configuración.")
            client_id = consumer.id_cliente
        elif self.db.get(Customer, client_id) is None:
            raise ResourceNotFoundError("Cliente no encontrado.")

        authorized = self._authorize_manual_discount(data.descuento_manual_pct, data.admin_username, data.admin_password)
        sale = Sale(
            id_turno=shift.id_turno,
            id_usuario=user_id,
            id_cliente=client_id,
            num_secuencial=f"TMP-{uuid4().hex[:12].upper()}",
            estado="BORRADOR",
            nota_espera=data.nota_espera,
        )
        self.db.add(sale)
        self.db.flush()
        aggregated_items: dict[int, Decimal] = {}
        for item in data.items:
            aggregated_items[item.id_producto] = aggregated_items.get(item.id_producto, Decimal("0")) + item.cantidad
        for product_id, requested_quantity in sorted(aggregated_items.items()):
            product = self.db.scalar(select(Product).where(Product.id_producto == product_id).with_for_update())
            if product is None or not product.activo:
                raise BusinessRuleError(f"El producto {product_id} no existe o está inactivo.")
            validate_quantity_for_unit(requested_quantity, product.unidad_medida)
            if product.stock_actual < requested_quantity:
                raise BusinessRuleError(f"Stock insuficiente para {product.nombre}: quedan {product.stock_actual}.")
            self.db.add(SaleDetail(
                id_venta=sale.id_venta,
                id_producto=product.id_producto,
                cantidad=quantity(requested_quantity),
                precio_unit=product.precio_venta,
                costo_unit_snapshot=product.costo_unit,
                descuento=Decimal("0.00"),
                subtotal=money(requested_quantity * product.precio_venta),
                tarifa_iva=product.tarifa_iva,
            ))
        self.db.flush()
        self._calculate_totals(sale, data.descuento_manual_pct)
        record_audit(db=self.db, user_id=user_id, entity="VENTA", action="CREAR_BORRADOR", new_value={"id_venta": sale.id_venta, "total": str(sale.total_pagar)})
        if authorized:
            record_audit(db=self.db, user_id=user_id, entity="VENTA", action="DESCUENTO_AUTORIZADO", new_value={"id_venta": sale.id_venta, "porcentaje": str(data.descuento_manual_pct), "autorizado_por": data.admin_username})
        self.db.commit()
        self.db.refresh(sale)
        return self._serialize(sale)

    def list(self, offset: int = 0, limit: int = 100, user_id: int | None = None) -> list[dict]:
        scoped_user_id = None if user_id is not None and self._can_view_all_sales(user_id) else user_id
        return [self._serialize(sale) for sale in self.repo.list(offset, limit, scoped_user_id)]

    def get(self, sale_id: int, user_id: int | None = None) -> dict:
        sale = self.repo.get(sale_id)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if user_id is not None:
            self._ensure_sale_access(sale, user_id)
        return self._serialize(sale)

    def suspend(self, sale_id: int, data: SaleSuspend, user_id: int) -> dict:
        sale = self.repo.get(sale_id, lock=True)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if sale.id_usuario != user_id or sale.estado != "BORRADOR":
            raise BusinessRuleError("Solo se puede suspender un borrador propio.")
        shift = self.db.scalar(select(CashShift).where(CashShift.id_turno == sale.id_turno).with_for_update())
        if shift is None or shift.estado != "ABIERTO":
            raise BusinessRuleError("No se puede suspender una venta fuera de un turno abierto.")
        sale.estado = "EN_ESPERA"
        sale.nota_espera = data.nota
        record_audit(db=self.db, user_id=user_id, entity="VENTA", action="SUSPENDER", new_value={"id_venta": sale.id_venta, "nota": data.nota})
        self.db.commit()
        self.db.refresh(sale)
        return self._serialize(sale)

    def resume(self, sale_id: int, user_id: int) -> dict:
        sale = self.repo.get(sale_id, lock=True)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if sale.id_usuario != user_id or sale.estado != "EN_ESPERA":
            raise BusinessRuleError("La venta no está en espera o no pertenece al usuario.")
        shift = self.db.scalar(select(CashShift).where(CashShift.id_turno == sale.id_turno).with_for_update())
        if shift is None or shift.estado != "ABIERTO":
            raise BusinessRuleError("No se puede recuperar una venta fuera de un turno abierto.")
        sale.estado = "BORRADOR"
        record_audit(db=self.db, user_id=user_id, entity="VENTA", action="RECUPERAR", new_value={"id_venta": sale.id_venta})
        self.db.commit()
        self.db.refresh(sale)
        return self._serialize(sale)

    def cancel_pending(self, sale_id: int, user_id: int) -> dict:
        sale = self.repo.get(sale_id, lock=True)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if sale.id_usuario != user_id or sale.estado not in {"BORRADOR", "EN_ESPERA"}:
            raise BusinessRuleError("Solo puede cancelar borradores o ventas en espera de su propio turno.")
        shift = self.db.scalar(select(CashShift).where(CashShift.id_turno == sale.id_turno).with_for_update())
        if shift is None or shift.estado != "ABIERTO":
            raise BusinessRuleError("La venta solo puede cancelarse durante su turno abierto.")
        previous_status = sale.estado
        sale.estado = "CANCELADA"
        record_audit(
            db=self.db,
            user_id=user_id,
            entity="VENTA",
            action="CANCELAR_BORRADOR",
            old_value={"estado": previous_status},
            new_value={"id_venta": sale.id_venta, "estado": "CANCELADA"},
            reason="Cancelación de venta no cobrada antes del cierre de caja.",
        )
        self.db.commit()
        self.db.refresh(sale)
        return self._serialize(sale)

    def _calculate_totals(self, sale: Sale, manual_pct: Decimal) -> None:
        details = self.repo.details(sale.id_venta)
        gross_by_product: dict[int, Decimal] = {}
        qty_by_product: dict[int, Decimal] = {}
        for detail in details:
            gross_by_product[detail.id_producto] = gross_by_product.get(detail.id_producto, Decimal("0")) + detail.cantidad * detail.precio_unit
            qty_by_product[detail.id_producto] = qty_by_product.get(detail.id_producto, Decimal("0")) + detail.cantidad

        promo_discounts: dict[int, Decimal] = {d.id_det_venta: Decimal("0") for d in details}
        promotions = self.repo.active_promotions(date.today())
        for promotion in promotions:
            links = self.repo.promotion_products(promotion.id_promocion)
            if not links:
                continue
            requirements = {link.id_producto: link.cant_minima for link in links}
            if promotion.tipo == "COMBO":
                if not all(qty_by_product.get(pid, Decimal("0")) >= minimum for pid, minimum in requirements.items()):
                    continue
                eligible_gross = sum((gross_by_product.get(pid, Decimal("0")) for pid in requirements), Decimal("0"))
                combo_discount = money(eligible_gross * promotion.valor_descuento / Decimal("100"))
                if eligible_gross <= 0:
                    continue
                for detail in details:
                    if detail.id_producto in requirements:
                        share = money(combo_discount * (detail.cantidad * detail.precio_unit) / eligible_gross)
                        promo_discounts[detail.id_det_venta] = max(promo_discounts[detail.id_det_venta], share)
                continue
            for detail in details:
                minimum = requirements.get(detail.id_producto)
                if minimum is None or detail.cantidad < minimum:
                    continue
                gross = detail.cantidad * detail.precio_unit
                if promotion.tipo == "PORCENTAJE":
                    discount = money(gross * promotion.valor_descuento / Decimal("100"))
                elif promotion.tipo == "2X1":
                    discount = money(Decimal(int(detail.cantidad // Decimal("2"))) * detail.precio_unit)
                elif promotion.tipo == "3X2":
                    discount = money(Decimal(int(detail.cantidad // Decimal("3"))) * detail.precio_unit)
                else:
                    discount = Decimal("0.00")
                promo_discounts[detail.id_det_venta] = max(promo_discounts[detail.id_det_venta], discount)

        gross_total = sum((d.cantidad * d.precio_unit for d in details), Decimal("0"))
        promo_total = sum((min(money(d.cantidad * d.precio_unit), promo_discounts[d.id_det_venta]) for d in details), Decimal("0.00"))
        discountable_total = max(Decimal("0.00"), gross_total - promo_total)
        manual_discount_total = money(discountable_total * manual_pct / Decimal("100"))
        remaining_manual = manual_discount_total
        subtotal_0 = Decimal("0.00")
        subtotal_taxed = Decimal("0.00")
        iva_total = Decimal("0.00")
        for index, detail in enumerate(details):
            gross = money(detail.cantidad * detail.precio_unit)
            promo_discount = min(gross, money(promo_discounts[detail.id_det_venta]))
            promo_net = gross - promo_discount
            if index == len(details) - 1:
                manual_share = min(promo_net, remaining_manual)
            elif discountable_total > 0:
                manual_share = min(promo_net, money(manual_discount_total * promo_net / discountable_total))
            else:
                manual_share = Decimal("0.00")
            remaining_manual = max(Decimal("0.00"), remaining_manual - manual_share)
            discount = money(promo_discount + manual_share)
            net = money(gross - discount)
            detail.descuento = discount
            detail.subtotal = net
            if detail.tarifa_iva == 0:
                subtotal_0 += net
            else:
                subtotal_taxed += net
                iva_total += money(net * detail.tarifa_iva / Decimal("100"))
        sale.subtotal_0 = money(subtotal_0)
        sale.subtotal_iva = money(subtotal_taxed)
        sale.total_iva = money(iva_total)
        sale.total_pagar = money(subtotal_0 + subtotal_taxed + iva_total)
        sale.descuento_manual = money(manual_discount_total - remaining_manual)

    def _consume_stock(self, sale: Sale, user_id: int) -> None:
        details = self.repo.details(sale.id_venta)
        product_ids = sorted({detail.id_producto for detail in details})
        products = {}
        for product_id in product_ids:
            product = self.db.scalar(select(Product).where(Product.id_producto == product_id).with_for_update())
            required = sum((d.cantidad for d in details if d.id_producto == product_id), Decimal("0"))
            if product is None or product.stock_actual < required:
                raise BusinessRuleError(f"Stock insuficiente para el producto {product_id}.")
            products[product_id] = product
        for detail in details:
            product = products[detail.id_producto]
            detail.costo_unit_snapshot = product.costo_unit
            remaining = detail.cantidad
            running_stock = product.stock_actual
            lots = list(self.db.scalars(
                select(InventoryLot)
                .where(InventoryLot.id_producto == product.id_producto, InventoryLot.cant_actual > 0)
                .order_by(InventoryLot.fecha_caducidad.asc().nulls_last(), InventoryLot.id_lote.asc())
                .with_for_update()
            ))
            for lot in lots:
                if remaining <= 0:
                    break
                taken = min(lot.cant_actual, remaining)
                before = running_stock
                lot.cant_actual = quantity(lot.cant_actual - taken)
                running_stock = quantity(running_stock - taken)
                remaining = quantity(remaining - taken)
                self.db.add(InventoryMovement(
                    id_producto=product.id_producto, id_lote=lot.id_lote, id_usuario=user_id,
                    tipo_mov="SALIDA_VENTA", cantidad=taken, stock_anterior=before,
                    stock_nuevo=running_stock, motivo=f"VENTA:{sale.id_venta}",
                ))
            if remaining > 0:
                raise BusinessRuleError(f"Los lotes disponibles no cuadran con el stock registrado de {product.nombre}. Revise el inventario.")
            product.stock_actual = running_stock

    def confirm(self, sale_id: int, data: SaleConfirm, user_id: int) -> dict:
        sale = self.repo.get(sale_id, lock=True)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if sale.id_usuario != user_id or sale.estado != "BORRADOR":
            raise BusinessRuleError("Solo se puede confirmar un borrador propio.")
        shift = self.db.scalar(select(CashShift).where(CashShift.id_turno == sale.id_turno).with_for_update())
        if shift is None or shift.estado != "ABIERTO":
            raise BusinessRuleError("El turno de caja asociado no está abierto.")
        paid_total = money(sum((p.monto for p in data.pagos), Decimal("0")))
        if paid_total < sale.total_pagar:
            raise BusinessRuleError("El total de los pagos no cubre el valor de la venta.")
        change = money(paid_total - sale.total_pagar)
        cash_total = money(sum((p.monto for p in data.pagos if p.medio_pago == "EFECTIVO"), Decimal("0")))
        if change > cash_total:
            raise BusinessRuleError("El vuelto no puede superar el efectivo recibido.")
        self._consume_stock(sale, user_id)
        cash_change_remaining = change
        cash_net = Decimal("0.00")
        for payment_data in data.pagos:
            change_for_payment = Decimal("0.00")
            if payment_data.medio_pago == "EFECTIVO" and cash_change_remaining > 0:
                change_for_payment = min(payment_data.monto, cash_change_remaining)
                cash_change_remaining = money(cash_change_remaining - change_for_payment)
            self.db.add(Payment(
                id_venta=sale.id_venta,
                medio_pago=payment_data.medio_pago,
                monto=money(payment_data.monto),
                vuelto=money(change_for_payment),
                referencia=payment_data.referencia,
            ))
            if payment_data.medio_pago == "EFECTIVO":
                cash_net += payment_data.monto - change_for_payment
        if cash_change_remaining > 0:
            raise BusinessRuleError("No existe efectivo suficiente para entregar el vuelto.")
        shift.efectivo_esperado = money(shift.efectivo_esperado + cash_net)
        parameters = self.db.scalar(select(GeneralParameter).where(GeneralParameter.id_parametro == 1).with_for_update())
        if parameters is None:
            parameters = GeneralParameter(id_parametro=1, nombre_comercial="Minimercado")
            self.db.add(parameters)
            self.db.flush()
        sequence = parameters.secuencial_ticket
        sale.num_secuencial = f"{sequence:09d}"
        parameters.secuencial_ticket += 1
        sale.estado = "CONFIRMADA"
        record_audit(db=self.db, user_id=user_id, entity="VENTA", action="CONFIRMAR", new_value={"id_venta": sale.id_venta, "ticket": sale.num_secuencial, "total": str(sale.total_pagar), "stock_descontado": True})
        self.db.commit()
        self.db.refresh(sale)
        return self._serialize(sale)

    def void(self, sale_id: int, data: SaleVoid, admin_id: int) -> dict:
        sale = self.repo.get(sale_id, lock=True)
        if sale is None:
            raise ResourceNotFoundError("Venta no encontrada.")
        if sale.estado != "CONFIRMADA":
            raise BusinessRuleError("Solo se pueden anular ventas confirmadas.")
        shift = self.db.scalar(select(CashShift).where(CashShift.id_turno == sale.id_turno).with_for_update())
        movements = list(self.db.scalars(
            select(InventoryMovement)
            .where(InventoryMovement.tipo_mov == "SALIDA_VENTA", InventoryMovement.motivo == f"VENTA:{sale.id_venta}")
            .order_by(InventoryMovement.id_mov_inv)
        ))
        if not movements:
            raise BusinessRuleError("No se encontró el historial de inventario de esta venta; no se puede anular automáticamente.")

        product_ids = sorted({movement.id_producto for movement in movements})
        products = {}
        for product_id in product_ids:
            product = self.db.scalar(select(Product).where(Product.id_producto == product_id).with_for_update())
            if product is None:
                raise ResourceNotFoundError("Producto de la venta no encontrado.")
            products[product_id] = product

        lot_ids = sorted({movement.id_lote for movement in movements if movement.id_lote is not None})
        lots = {}
        for lot_id in lot_ids:
            lot = self.db.scalar(select(InventoryLot).where(InventoryLot.id_lote == lot_id).with_for_update())
            if lot is None:
                raise ResourceNotFoundError("Lote de inventario de la venta no encontrado.")
            lots[lot_id] = lot

        for movement in movements:
            product = products[movement.id_producto]
            lot = lots.get(movement.id_lote) if movement.id_lote else None
            before = product.stock_actual
            if lot:
                lot.cant_actual = quantity(lot.cant_actual + movement.cantidad)
            product.stock_actual = quantity(product.stock_actual + movement.cantidad)
            self.db.add(InventoryMovement(
                id_producto=product.id_producto, id_lote=lot.id_lote if lot else None,
                id_usuario=admin_id, tipo_mov="ANULACION_VENTA", cantidad=movement.cantidad,
                stock_anterior=before, stock_nuevo=product.stock_actual,
                motivo=f"ANULACION:{sale.id_venta} - {data.motivo}",
            ))
        payments = self.repo.payments(sale.id_venta)
        cash_refund = money(sum((p.monto - p.vuelto for p in payments if p.medio_pago == "EFECTIVO"), Decimal("0")))
        cash_refund_recorded = False
        if shift and cash_refund > 0:
            same_day_closed_shift = (
                shift.estado == "CERRADO"
                and shift.fecha_cierre is not None
                and shift.fecha_cierre.date() == date.today()
                and sale.fecha_hora.date() == date.today()
            )
            if shift.estado == "ABIERTO":
                shift.efectivo_esperado = money(max(Decimal("0"), shift.efectivo_esperado - cash_refund))
                cash_refund_recorded = True
            elif same_day_closed_shift:
                cash_refund_recorded = True

            if cash_refund_recorded:
                self.db.add(CashMovement(
                    id_turno=shift.id_turno, id_usuario=admin_id, tipo_mov="ANULACION",
                    monto=cash_refund, concepto=f"Reverso de efectivo por venta anulada {sale.num_secuencial}",
                ))

        sale.estado = "ANULADA"
        record_audit(
            db=self.db,
            user_id=admin_id,
            entity="VENTA",
            action="ANULAR",
            old_value={"estado": "CONFIRMADA", "ticket": sale.num_secuencial},
            new_value={
                "estado": "ANULADA",
                "reembolso_efectivo": str(cash_refund),
                "reembolso_registrado_en_turno": cash_refund_recorded,
                "reembolso_pendiente_de_caja_actual": bool(cash_refund > 0 and not cash_refund_recorded),
            },
            reason=data.motivo,
        )
        self.db.commit()
        self.db.refresh(sale)
        return self._serialize(sale)
