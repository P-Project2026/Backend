from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel


class OCRIngredient(BaseModel):
    id: int | None = None
    name: str
    type: Literal['식재료', '조미료']
    quantity: Decimal | None = None
    unit: str
    expires_on: date | None = None


class ReceiptOCRResponse(BaseModel):
    items: list[OCRIngredient]
