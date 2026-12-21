from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.core.money import money
from app.modules.cash.models import CashMovement, CashShift
from app.modules.cash.repository import CashRepository
from app.modules.cash.schemas import CashCloseCreate, CashMovementCreate, CashOpenCreate
from app.modules.configuration.models import Role, User
from app.modules.sales.models import Payment, Sale

DENOMINATIONS = {
    "100": Decimal("100.00"), "50": Decimal("50.00"), "20": Decimal("20.00"),
    "10": Decimal("10.00"), "5": Decimal("5.00"), "2": Decimal("2.00"),
    "1": Decimal("1.00"), "0.50": Decimal("0.50"), "0.25": Decimal("0.25"),
    "0.10": Decimal("0.10"), "0.05": Decimal("0.05"), "0.01": Decimal("0.01"),
}


class CashService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CashRepository(db)

    def open_shift(self, data: CashOpenCreate, user_id: int) -> CashShift:
        if self.repo.open_for_register(data.numero_caja, lock=True):
            raise BusinessRuleError("La caja indicada ya tiene un turno abierto.")
        if self.repo.open_for_user(user_id):
            raise BusinessRuleError("El usuario ya tiene un turno de caja abierto.")
        shift = CashShift(
            id_usuario=user_id,
            numero_caja=data.numero_caja,
            fondo_inicial=money(data.fondo_inicial),
            efectivo_esperado=money(data.fondo_inicial),
            estado="ABIERTO",
        )
        try:
            self.db.add(shift)
            self.db.flush()
            record_audit(db=self.db, user_id=user_id, entity="CAJA_TURNO", action="APERTURA", new_value={"id_turno": shift.id_turno, "numero_caja": shift.numero_caja, "fondo_inicial": str(shift.fondo_inicial)})
            self.db.commit()
            self.db.refresh(shift)
            return shift
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessRuleError("La caja o el usuario ya tiene un turno abierto por otra operación concurrente.") from exc

    def current_shift(self, user_id: int) -> CashShift:
        shift = self.repo.open_for_user(user_id)
        if shift is None:
            raise ResourceNotFoundError("El usuario no tiene un turno de caja abierto.")
        return shift

    def list_shifts(self, offset: int = 0, limit: int = 100, actor_id: int | None = None) -> list[CashShift]:
        scoped_user_id = None
        if actor_id is not None:
            user = self.db.get(User, actor_id)
            role = self.db.get(Role, user.id_rol) if user else None
            if role is None or role.nombre not in {"ADMINISTRADOR", "CONTADOR"}:
                scoped_user_id = actor_id
        return self.repo.list(offset, limit, scoped_user_id)

    def add_movement(self, shift_id: int, data: CashMovementCreate, user_id: int) -> CashMovement:
        shift = self.repo.get(shift_id, lock=True)
        if shift is None:
            raise ResourceNotFoundError("Turno de caja no encontrado.")
        if shift.estado != "ABIERTO":
            raise BusinessRuleError("No se pueden registrar movimientos en un turno cerrado.")
        if shift.id_usuario != user_id:
            raise BusinessRuleError("Solo el cajero responsable puede modificar su turno.")
        amount = money(data.monto)
        if data.tipo_mov == "EGRESO" and amount > shift.efectivo_esperado:
            raise BusinessRuleError("El egreso supera el efectivo disponible en caja.")
        if data.tipo_mov == "INGRESO":
            shift.efectivo_esperado = money(shift.efectivo_esperado + amount)
        else:
            shift.efectivo_esperado = money(shift.efectivo_esperado - amount)
        movement = CashMovement(
            id_turno=shift.id_turno,
            id_usuario=user_id,
            tipo_mov=data.tipo_mov,
            monto=amount,
            concepto=data.concepto.strip(),
        )
        self.db.add(movement)
        record_audit(db=self.db, user_id=user_id, entity="MOVIMIENTO_CAJA", action=data.tipo_mov, new_value={"id_turno": shift_id, "monto": str(amount), "concepto": data.concepto})
        self.db.commit()
        self.db.refresh(movement)
        return movement

    def close_shift(self, shift_id: int, data: CashCloseCreate, user_id: int) -> dict:
        shift = self.repo.get(shift_id, lock=True)
        if shift is None:
            raise ResourceNotFoundError("Turno de caja no encontrado.")
        if shift.estado != "ABIERTO":
            raise BusinessRuleError("El turno ya está cerrado.")
        if shift.id_usuario != user_id:
            raise BusinessRuleError("Solo el cajero responsable puede cerrar su turno.")
        pending_sales = self.db.scalar(
            select(func.count(Sale.id_venta)).where(
                Sale.id_turno == shift_id,
                Sale.estado.in_(("BORRADOR", "EN_ESPERA")),
            )
        ) or 0
        if pending_sales:
            raise BusinessRuleError(
                f"No se puede cerrar la caja: existen {pending_sales} ventas sin cobrar. "
                "Recupérelas y confírmelas o cancélelas antes del cierre."
            )

        cash_count = Decimal("0.00")
        for denomination, count in data.denominaciones.items():
            if denomination not in DENOMINATIONS or count < 0:
                raise BusinessRuleError(f"Denominación o cantidad inválida: {denomination}.")
            cash_count += DENOMINATIONS[denomination] * count
        cash_count = money(cash_count)

        card_expected = self.db.scalar(
            select(func.coalesce(func.sum(Payment.monto), 0))
            .join(Sale, Sale.id_venta == Payment.id_venta)
            .where(Sale.id_turno == shift_id, Sale.estado == "CONFIRMADA", Payment.medio_pago == "TARJETA")
        )
        transfer_expected = self.db.scalar(
            select(func.coalesce(func.sum(Payment.monto), 0))
            .join(Sale, Sale.id_venta == Payment.id_venta)
            .where(Sale.id_turno == shift_id, Sale.estado == "CONFIRMADA", Payment.medio_pago == "TRANSFERENCIA")
        )
        card_expected = money(card_expected or 0)
        transfer_expected = money(transfer_expected or 0)
        cash_difference = money(cash_count - shift.efectivo_esperado)
        card_difference = money(data.tarjeta_contada - card_expected)
        transfer_difference = money(data.transferencia_contada - transfer_expected)
        total_difference = money(cash_difference + card_difference + transfer_difference)
        has_channel_difference = any(value != 0 for value in (cash_difference, card_difference, transfer_difference))
        if has_channel_difference and not (data.observacion and data.observacion.strip()):
            raise BusinessRuleError("Debe ingresar una observación cuando existe diferencia en cualquiera de los medios de pago.")

        shift.fecha_cierre = datetime.now(timezone.utc)
        shift.efectivo_contado = cash_count
        shift.tarjeta_contada = money(data.tarjeta_contada)
        shift.transferencia_contada = money(data.transferencia_contada)
        shift.diferencia = total_difference
        shift.observacion_cierre = data.observacion
        shift.estado = "CERRADO"
        record_audit(db=self.db, user_id=user_id, entity="CAJA_TURNO", action="CIERRE", old_value={"estado": "ABIERTO"}, new_value={"estado": "CERRADO", "efectivo_esperado": str(shift.efectivo_esperado), "efectivo_contado": str(cash_count), "tarjeta_esperada": str(card_expected), "tarjeta_contada": str(data.tarjeta_contada), "transferencia_esperada": str(transfer_expected), "transferencia_contada": str(data.transferencia_contada), "diferencia": str(total_difference)})
        self.db.commit()
        self.db.refresh(shift)
        return {
            "turno": shift,
            "efectivo_esperado": shift.efectivo_esperado,
            "efectivo_contado": cash_count,
            "diferencia_efectivo": cash_difference,
            "tarjeta_esperada": card_expected,
            "tarjeta_contada": shift.tarjeta_contada,
            "diferencia_tarjeta": card_difference,
            "transferencia_esperada": transfer_expected,
            "transferencia_contada": shift.transferencia_contada,
            "diferencia_transferencia": transfer_difference,
            "diferencia_total": total_difference,
        }
