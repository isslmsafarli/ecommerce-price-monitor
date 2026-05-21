from decimal import Decimal

from ecommerce_price_monitor.scraper import category_from_url, parse_price


def test_parse_price_handles_common_formats() -> None:
    assert parse_price("$1,299.99") == Decimal("1299.99")
    assert parse_price("EUR 1.299,99") == Decimal("1299.99")
    assert parse_price("45 AZN") == Decimal("45.00")


def test_category_from_url_uses_last_path_segment() -> None:
    assert category_from_url("https://example.com/shop/laptops") == "laptops"
