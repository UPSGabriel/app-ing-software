"""Importa todos los modelos para registrar sus tablas en Base.metadata."""

from app.modules.configuration.models import AuditLog, GeneralParameter, Role, User, UserSession
from app.modules.catalog.models import Category, Product
from app.modules.suppliers.models import Purchase, PurchaseDetail, Supplier
from app.modules.inventory.models import InventoryLot, InventoryMovement
from app.modules.sales.models import Payment, Promotion, PromotionProduct, Sale, SaleDetail
from app.modules.cash.models import CashMovement, CashShift
from app.modules.customers.models import Customer

__all__ = [
    "AuditLog", "CashMovement", "CashShift", "Category", "Customer",
    "GeneralParameter", "InventoryLot", "InventoryMovement", "Payment",
    "Product", "Promotion", "PromotionProduct", "Purchase", "PurchaseDetail",
    "Role", "Sale", "SaleDetail", "Supplier", "User", "UserSession",
]
