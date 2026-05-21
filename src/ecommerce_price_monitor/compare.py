from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from .models import Change, Product


def detect_changes(previous: list[Product], current: list[Product]) -> list[Change]:
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    previous_by_id = {product.identity: product for product in previous}
    current_by_id = {product.identity: product for product in current}

    changes: list[Change] = []

    for identity, product in current_by_id.items():
        old = previous_by_id.get(identity)
        if old is None:
            changes.append(
                Change(
                    title=product.title,
                    old_price=None,
                    new_price=product.price,
                    change_amount=None,
                    percent_change=None,
                    direction="new",
                    timestamp=timestamp,
                )
            )
            continue

        if old.price == product.price:
            continue

        amount = (product.price - old.price).quantize(Decimal("0.01"))
        percent = ((amount / old.price) * Decimal("100")).quantize(Decimal("0.01")) if old.price else None
        changes.append(
            Change(
                title=product.title,
                old_price=old.price,
                new_price=product.price,
                change_amount=amount,
                percent_change=percent,
                direction="up" if amount > 0 else "down",
                timestamp=timestamp,
            )
        )

    for identity, product in previous_by_id.items():
        if identity not in current_by_id:
            changes.append(
                Change(
                    title=product.title,
                    old_price=product.price,
                    new_price=None,
                    change_amount=None,
                    percent_change=None,
                    direction="removed",
                    timestamp=timestamp,
                )
            )

    return changes


def biggest_drop(changes: list[Change]) -> Change | None:
    drops = [change for change in changes if change.direction == "down" and change.change_amount is not None]
    return min(drops, key=lambda change: change.change_amount, default=None)


def biggest_increase(changes: list[Change]) -> Change | None:
    increases = [change for change in changes if change.direction == "up" and change.change_amount is not None]
    return max(increases, key=lambda change: change.change_amount, default=None)
