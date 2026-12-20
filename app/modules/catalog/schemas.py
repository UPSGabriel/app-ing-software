from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=255)


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str | None
    is_active: bool


class ProductCreate(BaseModel):
    barcode: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=2, max_length=160)
    category_id: int = Field(gt=0)
    unit: str = Field(default="unidad", max_length=20)
    purchase_cost: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=4)
    sale_price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    vat_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100, max_digits=5, decimal_places=2)
    minimum_stock: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=3)
    is_perishable: bool = False


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    barcode: str
    name: str
    category_id: int
    unit: str
    purchase_cost: Decimal
    sale_price: Decimal
    vat_rate: Decimal
    minimum_stock: Decimal
    is_perishable: bool
    is_active: bool
