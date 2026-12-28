from datetime import date
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.money import money, quantity
from app.core.quantities import validate_quantity_for_unit
from app.modules.catalog.models import Product
from app.modules.configuration.models import GeneralParameter
from app.modules.inventory.models import InventoryLot, InventoryMovement
from app.modules.inventory.repository import InventoryRepository
from app.modules.suppliers.models import Purchase, PurchaseDetail
from app.modules.inventory.schemas import InventoryAdjustmentCreate, InventoryLabelBatchCreate, InventoryLabelCreate


class InventoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = InventoryRepository(db)

    def movements(self, product_id: int | None = None, offset: int = 0, limit: int = 100) -> list[dict]:
        result = []
        for movement in self.repo.movements(product_id, offset, limit):
            product = self.db.get(Product, movement.id_producto)
            result.append({
                "id_mov_inv": movement.id_mov_inv,
                "id_producto": movement.id_producto,
                "nombre_producto": product.nombre if product else "",
                "id_lote": movement.id_lote,
                "tipo_mov": movement.tipo_mov,
                "cantidad": movement.cantidad,
                "stock_anterior": movement.stock_anterior,
                "stock_nuevo": movement.stock_nuevo,
                "fecha_hora": movement.fecha_hora,
                "motivo": movement.motivo,
            })
        return result

    def alerts(self) -> list[dict]:
        result = []
        for product in self.repo.low_stock():
            result.append({
                "tipo_alerta": "STOCK_BAJO",
                "id_producto": product.id_producto,
                "nombre_producto": product.nombre,
                "codigo_barras": product.codigo_barras,
                "stock_actual": product.stock_actual,
                "stock_minimo": product.stock_minimo,
                "mensaje": f"Stock bajo: quedan {product.stock_actual} {product.unidad_medida}.",
            })
        parameters = self.db.get(GeneralParameter, 1)
        days = parameters.dias_alerta_caducidad if parameters else 15
        for lot, product in self.repo.expiring_lots(days):
            result.append({
                "tipo_alerta": "PROXIMO_A_CADUCAR",
                "id_producto": product.id_producto,
                "nombre_producto": product.nombre,
                "codigo_barras": product.codigo_barras,
                "stock_actual": product.stock_actual,
                "stock_minimo": product.stock_minimo,
                "id_lote": lot.id_lote,
                "fecha_caducidad": lot.fecha_caducidad,
                "cantidad_lote": lot.cant_actual,
                "mensaje": f"Lote {lot.numero_lote} próximo a caducar el {lot.fecha_caducidad}.",
            })
        return result

    def label_data(self, product_id: int, data: InventoryLabelCreate) -> dict:
        product = self.db.get(Product, product_id)
        if product is None or not product.activo:
            raise ResourceNotFoundError("Producto no encontrado o inactivo.")
        final_price = money(product.precio_venta * (1 + product.tarifa_iva / 100))
        return {
            "id_producto": product.id_producto,
            "nombre": product.nombre,
            "codigo_barras": product.codigo_barras,
            "formato_codigo": "CODE128",
            "precio_base": product.precio_venta,
            "tarifa_iva": product.tarifa_iva,
            "precio_final": final_price,
            "unidad_medida": product.unidad_medida,
            "copias": data.copias,
        }

    def label_batch(self, data: InventoryLabelBatchCreate) -> list[dict]:
        if data.product_ids:
            products = list(self.db.scalars(
                select(Product)
                .where(Product.id_producto.in_(data.product_ids), Product.activo.is_(True))
                .order_by(Product.nombre)
            ))
            if len(products) != len(data.product_ids):
                raise ResourceNotFoundError("Uno o más productos seleccionados no existen o están inactivos.")
        elif data.category_id is not None:
            products = list(self.db.scalars(
                select(Product)
                .where(Product.id_categoria == data.category_id, Product.activo.is_(True))
                .order_by(Product.nombre)
            ))
        else:
            purchase = self.db.get(Purchase, data.purchase_id)
            if purchase is None:
                raise ResourceNotFoundError("Recepción de compra no encontrada.")
            products = list(self.db.scalars(
                select(Product)
                .join(PurchaseDetail, PurchaseDetail.id_producto == Product.id_producto)
                .where(
                    PurchaseDetail.id_compra == purchase.id_compra,
                    PurchaseDetail.cant_recibida > 0,
                    Product.activo.is_(True),
                )
                .order_by(Product.nombre)
            ))
        if not products:
            raise ResourceNotFoundError("No hay productos activos para generar etiquetas.")
        label_request = InventoryLabelCreate(copias=data.copies_per_product)
        return [self.label_data(product.id_producto, label_request) for product in products]

    def adjust(self, data: InventoryAdjustmentCreate, actor_id: int) -> dict:
        product = self.db.scalar(select(Product).where(Product.id_producto == data.id_producto).with_for_update())
        if product is None or not product.activo:
            raise ResourceNotFoundError("Producto no encontrado o inactivo.")
        amount = quantity(data.cantidad)
        validate_quantity_for_unit(amount, product.unidad_medida)
        before = product.stock_actual
        if data.tipo == "SALIDA" and before < amount:
            raise BusinessRuleError("El ajuste dejaría el inventario por debajo de cero.")
        if data.tipo == "ENTRADA":
            if product.es_perecible and data.fecha_caducidad is None:
                raise BusinessRuleError("El ingreso de un producto perecible requiere fecha de caducidad.")
            if data.fecha_caducidad and data.fecha_caducidad < date.today():
                raise BusinessRuleError("No se puede ingresar un lote vencido.")
            lot_number = data.numero_lote.strip() if data.numero_lote else f"AJ-{product.id_producto}-{uuid4().hex[:8].upper()}"
            location = data.ubicacion.strip().upper()
            lot = self.db.scalar(
                select(InventoryLot)
                .where(InventoryLot.id_producto == product.id_producto, InventoryLot.numero_lote == lot_number)
                .with_for_update()
            )
            if lot:
                if lot.fecha_caducidad != data.fecha_caducidad or lot.ubicacion != location:
                    raise BusinessRuleError("El lote ya existe con una fecha de caducidad o ubicación diferente.")
                lot.cant_actual = quantity(lot.cant_actual + amount)
            else:
                lot = InventoryLot(
                    id_producto=product.id_producto,
                    numero_lote=lot_number,
                    fecha_caducidad=data.fecha_caducidad,
                    cant_actual=amount,
                    ubicacion=location,
                )
                self.db.add(lot)
                self.db.flush()
            product.stock_actual = quantity(before + amount)
            self.db.add(InventoryMovement(
                id_producto=product.id_producto, id_lote=lot.id_lote, id_usuario=actor_id,
                tipo_mov="AJUSTE_ENTRADA", cantidad=amount, stock_anterior=before,
                stock_nuevo=product.stock_actual, motivo=data.motivo,
            ))
        else:
            remaining = amount
            running_stock = before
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
                stock_before_movement = running_stock
                lot.cant_actual = quantity(lot.cant_actual - taken)
                running_stock = quantity(running_stock - taken)
                remaining = quantity(remaining - taken)
                self.db.add(InventoryMovement(
                    id_producto=product.id_producto, id_lote=lot.id_lote, id_usuario=actor_id,
                    tipo_mov="AJUSTE_SALIDA", cantidad=taken,
                    stock_anterior=stock_before_movement, stock_nuevo=running_stock, motivo=data.motivo,
                ))
            if remaining > 0:
                raise BusinessRuleError("Los lotes disponibles no coinciden con el stock del producto.")
            product.stock_actual = running_stock
        record_audit(db=self.db, user_id=actor_id, entity="INVENTARIO", action="AJUSTE", old_value={"id_producto": product.id_producto, "stock": str(before)}, new_value={"tipo": data.tipo, "cantidad": str(amount), "stock": str(product.stock_actual)}, reason=data.motivo)
        self.db.commit()
        self.db.refresh(product)
        return {"id_producto": product.id_producto, "nombre": product.nombre, "stock_anterior": before, "stock_actual": product.stock_actual, "tipo_ajuste": data.tipo}
