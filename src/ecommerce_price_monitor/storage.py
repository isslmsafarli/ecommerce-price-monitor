from __future__ import annotations

import csv
import hashlib
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

from .models import Change, Product


HISTORY_FIELDS = ["product_title", "price", "url", "category", "timestamp"]
CHANGE_FIELDS = [
    "product_title",
    "old_price",
    "new_price",
    "change_amount",
    "percent_change",
    "direction",
    "timestamp",
]


def page_id(url: str) -> str:
    parsed = urlparse(url)
    normalized = f"{parsed.netloc}{parsed.path}".strip("/").lower()
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    slug = "".join(char if char.isalnum() else "-" for char in normalized)[:50].strip("-")
    return f"{slug or 'page'}-{digest}"


def ensure_data_dirs(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "snapshots").mkdir(parents=True, exist_ok=True)


def append_history(data_dir: Path, products: list[Product]) -> Path:
    ensure_data_dirs(data_dir)
    path = data_dir / "price_history.csv"
    _append_rows(path, HISTORY_FIELDS, [product_to_row(product) for product in products])
    return path


def save_latest_snapshot(data_dir: Path, source_url: str, products: list[Product]) -> Path:
    ensure_data_dirs(data_dir)
    path = latest_snapshot_path(data_dir, source_url)
    _write_rows(path, HISTORY_FIELDS, [product_to_row(product) for product in products])
    return path


def load_latest_snapshot(data_dir: Path, source_url: str) -> list[Product]:
    path = latest_snapshot_path(data_dir, source_url)
    if not path.exists():
        return []

    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        return [
            Product(
                title=row["product_title"],
                price=Decimal(row["price"]),
                url=row["url"],
                category=row["category"],
                timestamp=row["timestamp"],
            )
            for row in rows
        ]


def latest_snapshot_path(data_dir: Path, source_url: str) -> Path:
    return data_dir / "snapshots" / f"{page_id(source_url)}_latest_snapshot.csv"


def write_changes(data_dir: Path, changes: list[Change]) -> Path:
    ensure_data_dirs(data_dir)
    path = data_dir / "price_changes.csv"
    _write_rows(path, CHANGE_FIELDS, [change_to_row(change) for change in changes])
    return path


def product_to_row(product: Product) -> dict[str, str]:
    return {
        "product_title": product.title,
        "price": format_decimal(product.price),
        "url": product.url,
        "category": product.category,
        "timestamp": product.timestamp,
    }


def change_to_row(change: Change) -> dict[str, str]:
    return {
        "product_title": change.title,
        "old_price": format_optional_decimal(change.old_price),
        "new_price": format_optional_decimal(change.new_price),
        "change_amount": format_optional_decimal(change.change_amount),
        "percent_change": format_optional_decimal(change.percent_change),
        "direction": change.direction,
        "timestamp": change.timestamp,
    }


def format_decimal(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01'))}"


def format_optional_decimal(value: Decimal | None) -> str:
    return "" if value is None else format_decimal(value)


def _append_rows(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    file_exists = path.exists() and path.stat().st_size > 0
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)


def _write_rows(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
