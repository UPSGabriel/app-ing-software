from datetime import date
from decimal import Decimal

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.money import money, quantity, unit_cost
from app.core.quantities import validate_quantity_for_unit
from app.core.validators import validate_ecuadorian_ruc
from app.modules.catalog.models import Product
from app.modules.inventory.models import InventoryLot, InventoryMovement
from app.modules.suppliers.models import Purchase, PurchaseDetail, Supplier
from app.modules.suppliers.repository import PurchaseRepository, SupplierRepository
from app.modules.suppliers.schemas import PurchaseCreate, ReceivePurchase, SupplierCreate, SupplierUpdate


class SupplierService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.suppliers = SupplierRepository(db)

    def list(self, offset: int = 0, limit: int = 100) -> list[Supplier]:
        return self.suppliers.list(offset, limit)

    def create(self, data: SupplierCreate, actor_id: int) -> Supplier:
        if not validate_ecuadorian_ruc(data.ruc):
            raise BusinessRuleError("El RUC ecuatoriano no es válido.")
        if self.suppliers.by_ruc(data.ruc):
            raise BusinessRuleError("El RUC ya está registrado.")
        supplier = Supplier(**data.model_dump())
        try:
            self.db.add(supplier)
            self.db.flush()
            record_audit(db=self.db, user_id=actor_id, entity="PROVEEDOR", action="CREAR", new_value={"id_proveedor": supplier.id_proveedor, "ruc": supplier.ruc})
            self.db.commit()
            self.db.refresh(supplier)
            return supplier
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("No se pudo registrar el proveedor.") from exc

    def update(self, supplier_id: int, data: SupplierUpdate, actor_id: int) -> Supplier:
        supplier = self.suppliers.get(supplier_id)
        if supplier is None:
            raise ResourceNotFoundError("Proveedor no encontrado.")
        old = {"razon_social": supplier.razon_social, "activo": supplier.activo}
        values = data.model_dump(exclude_unset=True)
        if values.get("ruc"):
            if not validate_ecuadorian_ruc(values["ruc"]):
                raise BusinessRuleError("El RUC ecuatoriano no es válido.")
            duplicate = self.suppliers.by_ruc(values["ruc"])
            if duplicate and duplicate.id_proveedor != supplier_id:
                raise BusinessRuleError("El RUC ya está registrado por otro proveedor.")
        for key, value in values.items():
            if value is not None:
                setattr(supplier, key, value)
        record_audit(db=self.db, user_id=actor_id, entity="PROVEEDOR", action="ACTUALIZAR", old_value=old, new_value={"razon_social": supplier.razon_social, "activo": supplier.activo})
        self.db.commit()
        self.db.refresh(supplier)
        return supplier


class PurchaseService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PurchaseRepository(db)

    def _serialize(self, purchase: Purchase) -> dict:
        supplier = self.db.get(Supplier, purchase.id_proveedor)
        details = self.repo.details(purchase.id_compra)
        result_details = []
        for detail in details:
            product = self.db.get(Product, detail.id_producto)
            previous_cost = self.db.scalar(
                select(PurchaseDetail.costo_unit)
                .join(Purchase, Purchase.id_compra == PurchaseDetail.id_compra)
                .where(
                    PurchaseDetail.id_producto == detail.id_producto,
                    or_(
                        Purchase.fecha_compra < purchase.fecha_compra,
                        and_(Purchase.fecha_compra == purchase.fecha_compra, Purchase.id_compra < purchase.id_compra),
                    ),
                )
                .order_by(Purchase.fecha_compra.desc(), Purchase.id_compra.desc())
                .limit(1)
            )
            result_details.append({
                "id_det_compra": detail.id_det_compra,
                "id_producto": detail.id_producto,
                "nombre_producto": product.nombre if product else "Producto",
                "cant_pedida": detail.cant_pedida,
                "cant_recibida": detail.cant_recibida,
                "costo_unit": detail.costo_unit,
                "descuento": detail.descuento,
                "subtotal": detail.subtotal,
                "alerta_variacion_costo": bool(previous_cost is not None and detail.costo_unit > previous_cost),
            })
        return {
            "id_compra": purchase.id_compra,
            "id_proveedor": purchase.id_proveedor,
            "razon_social_proveedor": supplier.razon_social if supplier else "",
            "id_usuario": purchase.id_usuario,
            "numero_factura": purchase.numero_factura,
            "fecha_compra": purchase.fecha_compra,
            "subtotal": purchase.subtotal,
            "iva": purchase.iva,
            "total": purchase.total,
            "estado": purchase.estado,
            "observacion": purchase.observacion,
            "detalles": result_details,
        }

    def list(
        self,
        supplier_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        product_id: int | None = None,
        status: str | None = None,
        document: str | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[dict]:
        if start_date and end_date and end_date < start_date:
            raise BusinessRuleError("La fecha final no puede ser anterior a la inicial.")
        allowed_statuses = {"PEDIDO", "RECIBIDA_PARCIAL", "COMPLETADA", "ANULADA"}
        if status is not None and status not in allowed_statuses:
            raise BusinessRuleError("El estado de compra no es válido.")
        purchases = self.repo.list(supplier_id, start_date, end_date, product_id, status, document, offset, limit)
        return [self._serialize(p) for p in purchases]

    def get(self, purchase_id: int) -> dict:
        purchase = self.repo.get(purchase_id)
        if purchase is None:
            raise ResourceNotFoundError("Compra no encontrada.")
        return self._serialize(purchase)

    def create(self, data: PurchaseCreate, actor_id: int) -> dict:
        supplier = self.db.get(Supplier, data.id_proveedor)
        if supplier is None or not supplier.activo:
            raise BusinessRuleError("El proveedor no existe o está inactivo.")
        invoice_number = data.numero_factura.strip()
        duplicate = self.db.scalar(select(Purchase).where(
            Purchase.id_proveedor == data.id_proveedor,
            Purchase.numero_factura == invoice_number,
        ))
        if duplicate:
            raise BusinessRuleError("Ese número de documento ya está registrado para el proveedor.")
        product_ids = [item.id_producto for item in data.detalles]
        if len(product_ids) != len(set(product_ids)):
            raise BusinessRuleError("No repita un producto dentro de la misma compra.")
        subtotal = Decimal("0.00")
        iva_total = Decimal("0.00")
        detail_rows: list[PurchaseDetail] = []
        for item in sorted(data.detalles, key=lambda row: row.id_producto):
            product = self.db.scalar(select(Product).where(Product.id_producto == item.id_producto).with_for_update())
            if product is None or not product.activo:
                raise BusinessRuleError(f"El producto {item.id_producto} no existe o está inactivo.")
            validate_quantity_for_unit(item.cant_pedida, product.unidad_medida, "cantidad pedida")
            cost = unit_cost(item.costo_unit)
            line_base = money(item.cant_pedida * cost - item.descuento)
            if line_base < 0:
                raise BusinessRuleError("El descuento no puede superar el valor de la línea.")
            line_vat = money(line_base * product.tarifa_iva / Decimal("100"))
            subtotal += line_base
            iva_total += line_vat
            detail_rows.append(PurchaseDetail(
                id_producto=product.id_producto,
                cant_pedida=quantity(item.cant_pedida),
                cant_recibida=Decimal("0.000"),
                costo_unit=cost,
                descuento=money(item.descuento),
                subtotal=line_base,
            ))
        purchase = Purchase(
            id_proveedor=data.id_proveedor,
            id_usuario=actor_id,
            numero_factura=invoice_number,
            fecha_compra=data.fecha_compra,
            subtotal=money(subtotal),
            iva=money(iva_total),
            total=money(subtotal + iva_total),
            estado="PEDIDO",
            observacion=data.observacion,
        )
        try:
            self.db.add(purchase)
            self.db.flush()
            for detail in detail_rows:
                detail.id_compra = purchase.id_compra
                self.db.add(detail)
            record_audit(db=self.db, user_id=actor_id, entity="COMPRA", action="CREAR", new_value={"id_compra": purchase.id_compra, "numero_factura": purchase.numero_factura, "total": str(purchase.total)})
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("El documento ya fue registrado para este proveedor.") from exc
        self.db.refresh(purchase)
        return self._serialize(purchase)

    def cancel(self, purchase_id: int, reason: str, actor_id: int) -> dict:
        purchase = self.repo.get(purchase_id, lock=True)
        if purchase is None:
            raise ResourceNotFoundError("Compra no encontrada.")
        if purchase.estado not in {"PEDIDO", "RECIBIDA_PARCIAL"}:
            raise BusinessRuleError("Solo se pueden anular pedidos pendientes o con recepción parcial.")
        details = self.repo.details(purchase_id, lock=True)
        received = [
            {"id_det_compra": detail.id_det_compra, "id_producto": detail.id_producto, "cantidad_recibida": str(detail.cant_recibida)}
            for detail in details if detail.cant_recibida > 0
        ]
        previous_status = purchase.estado
        purchase.estado = "ANULADA"
        record_audit(
            db=self.db,
            user_id=actor_id,
            entity="COMPRA",
            action="ANULAR",
            old_value={"estado": previous_status},
            new_value={"id_compra": purchase_id, "estado": "ANULADA", "recepciones_conservadas": received},
            reason=reason,
        )
        self.db.commit()
        self.db.refresh(purchase)
        return self._serialize(purchase)

    def receive(self, purchase_id: int, data: ReceivePurchase, actor_id: int) -> dict:
        purchase = self.repo.get(purchase_id, lock=True)
        if purchase is None:
            raise ResourceNotFoundError("Compra no encontrada.")
        if purchase.estado in {"COMPLETADA", "ANULADA"}:
            raise BusinessRuleError("La compra ya está completada o anulada.")
        details = {d.id_det_compra: d for d in self.repo.details(purchase_id, lock=True)}
        item_ids = [item.id_det_compra for item in data.items]
        if len(item_ids) != len(set(item_ids)):
            raise BusinessRuleError("No repita el mismo detalle dentro de una recepción.")
        changes = []
        affected_products: dict[int, Product] = {}
        ordered_items = sorted(
            data.items,
            key=lambda item: details[item.id_det_compra].id_producto if item.id_det_compra in details else -1,
        )
        for item in ordered_items:
            detail = details.get(item.id_det_compra)
            if detail is None:
                raise BusinessRuleError("El detalle indicado no pertenece a esta compra.")
            remaining = detail.cant_pedida - detail.cant_recibida
            received = quantity(item.cantidad_recibida)
            if received > remaining:
                raise BusinessRuleError("La cantidad recibida supera la cantidad pendiente.")
            product = self.db.scalar(select(Product).where(Product.id_producto == detail.id_producto).with_for_update())
            if product is None:
                raise ResourceNotFoundError("Producto asociado a la compra no encontrado.")
            affected_products[product.id_producto] = product
            validate_quantity_for_unit(received, product.unidad_medida, "cantidad recibida")
            if product.es_perecible and item.fecha_caducidad is None:
                raise BusinessRuleError(f"El producto perecible {product.nombre} requiere fecha de caducidad.")
            if item.fecha_caducidad and item.fecha_caducidad < date.today():
                raise BusinessRuleError("No se puede recibir un lote vencido.")
            if item.fecha_caducidad and item.fecha_caducidad < purchase.fecha_compra:
                raise BusinessRuleError("La fecha de caducidad no puede ser anterior a la compra.")
            before = product.stock_actual
            lot_number = item.numero_lote.strip()
            location = item.ubicacion.strip().upper()
            lot = self.db.scalar(
                select(InventoryLot)
                .where(InventoryLot.id_producto == product.id_producto, InventoryLot.numero_lote == lot_number)
                .with_for_update()
            )
            if lot:
                if lot.fecha_caducidad != item.fecha_caducidad or lot.ubicacion != location:
                    raise BusinessRuleError("El lote ya existe con una fecha de caducidad o ubicación diferente.")
                lot.cant_actual = quantity(lot.cant_actual + received)
            else:
                lot = InventoryLot(
                    id_producto=product.id_producto,
                    numero_lote=lot_number,
                    fecha_caducidad=item.fecha_caducidad,
                    cant_actual=received,
                    ubicacion=location,
                )
                self.db.add(lot)
                self.db.flush()
            product.stock_actual = quantity(product.stock_actual + received)
            detail.cant_recibida = quantity(detail.cant_recibida + received)
            self.db.add(InventoryMovement(
                id_producto=product.id_producto,
                id_lote=lot.id_lote,
                id_usuario=actor_id,
                tipo_mov="ENTRADA_COMPRA",
                cantidad=received,
                stock_anterior=before,
                stock_nuevo=product.stock_actual,
                motivo=f"Recepción compra {purchase.numero_factura}",
            ))
            changes.append({"producto": product.nombre, "cantidad": str(received), "stock_anterior": str(before), "stock_nuevo": str(product.stock_actual)})
        self.db.flush()
        for product_id, product in affected_products.items():
            latest_received_cost = self.db.scalar(
                select(PurchaseDetail.costo_unit)
                .join(Purchase, Purchase.id_compra == PurchaseDetail.id_compra)
                .where(
                    PurchaseDetail.id_producto == product_id,
                    PurchaseDetail.cant_recibida > 0,
                )
                .order_by(Purchase.fecha_compra.desc(), Purchase.id_compra.desc())
                .limit(1)
            )
            if latest_received_cost is not None:
                product.costo_unit = latest_received_cost

        all_details = self.repo.details(purchase_id, lock=True)
        purchase.estado = "COMPLETADA" if all(d.cant_recibida == d.cant_pedida for d in all_details) else "RECIBIDA_PARCIAL"
        record_audit(db=self.db, user_id=actor_id, entity="COMPRA", action="RECIBIR_MERCADERIA", new_value={"id_compra": purchase_id, "items": changes, "estado": purchase.estado})
        self.db.commit()
        self.db.refresh(purchase)
        return self._serialize(purchase)
