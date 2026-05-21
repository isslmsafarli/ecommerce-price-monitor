from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    title: str
    price: Decimal
    url: str
    category: str
    timestamp: str

    @property
    def identity(self) -> str:
        return self.url.strip().lower() or self.title.strip().lower()


@dataclass(frozen=True)
class Change:
    title: str
    old_price: Decimal | None
    new_price: Decimal | None
    change_amount: Decimal | None
    percent_change: Decimal | None
    direction: str
    timestamp: str
