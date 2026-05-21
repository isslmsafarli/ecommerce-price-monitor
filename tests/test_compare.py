from decimal import Decimal

from ecommerce_price_monitor.compare import biggest_drop, biggest_increase, detect_changes
from ecommerce_price_monitor.models import Product


def product(title: str, price: str, url: str = "") -> Product:
    return Product(title=title, price=Decimal(price), url=url, category="test", timestamp="2026-05-21T00:00:00+00:00")


def test_detects_price_directions_new_and_removed() -> None:
    previous = [
        product("Laptop", "1000.00", "https://example.com/laptop"),
        product("Mouse", "40.00", "https://example.com/mouse"),
        product("Old Keyboard", "80.00", "https://example.com/old-keyboard"),
    ]
    current = [
        product("Laptop", "900.00", "https://example.com/laptop"),
        product("Mouse", "45.00", "https://example.com/mouse"),
        product("Webcam", "60.00", "https://example.com/webcam"),
    ]

    changes = detect_changes(previous, current)
    directions = {change.title: change.direction for change in changes}

    assert directions == {
        "Laptop": "down",
        "Mouse": "up",
        "Webcam": "new",
        "Old Keyboard": "removed",
    }


def test_biggest_drop_and_increase_use_change_amount() -> None:
    previous = [
        product("A", "100.00", "https://example.com/a"),
        product("B", "200.00", "https://example.com/b"),
    ]
    current = [
        product("A", "80.00", "https://example.com/a"),
        product("B", "260.00", "https://example.com/b"),
    ]

    changes = detect_changes(previous, current)

    assert biggest_drop(changes).title == "A"
    assert biggest_increase(changes).title == "B"
