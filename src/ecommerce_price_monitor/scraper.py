from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin, urlparse

from .models import Product


PRICE_RE = re.compile(
    r"(?:(?:USD|EUR|GBP|AZN|CAD|AUD)\s*)?[$€£₼]?\s*"
    r"(?P<number>\d{1,3}(?:[,\s.]\d{3})*(?:[,.]\d{2})|\d+(?:[,.]\d{2})?)"
    r"\s*(?:USD|EUR|GBP|AZN|CAD|AUD|₼|€|£|\$)?",
    re.IGNORECASE,
)


def scrape_products(
    url: str,
    *,
    category: str | None = None,
    limit: int | None = None,
    timeout_ms: int = 30000,
) -> list[Product]:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    resolved_category = category or category_from_url(url)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1366, "height": 900},
        )
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
            except PlaywrightTimeoutError:
                pass
            _scroll_listing(page)
            raw_products = page.evaluate(_EXTRACT_PRODUCTS_JS)
        finally:
            browser.close()

    products: list[Product] = []
    seen: set[str] = set()

    for raw in raw_products:
        title = clean_text(raw.get("title", ""))
        product_url = urljoin(url, raw.get("url", "")).split("#", 1)[0]
        price = parse_price(raw.get("price", ""))

        if not title or price is None:
            continue

        key = (product_url or title).strip().lower()
        if key in seen:
            continue
        seen.add(key)

        products.append(
            Product(
                title=title,
                price=price,
                url=product_url,
                category=resolved_category,
                timestamp=timestamp,
            )
        )

        if limit and len(products) >= limit:
            break

    return products


def _scroll_listing(page) -> None:
    for _ in range(5):
        page.mouse.wheel(0, 1400)
        page.wait_for_timeout(700)


def category_from_url(url: str) -> str:
    parsed = urlparse(url)
    path_parts = [part for part in parsed.path.split("/") if part]
    if path_parts:
        return path_parts[-1].replace("-", " ").replace("_", " ").strip() or parsed.netloc
    return parsed.netloc or "unknown"


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def parse_price(value: str) -> Decimal | None:
    value = clean_text(value)
    match = PRICE_RE.search(value)
    if not match:
        return None

    number = match.group("number").replace(" ", "")
    if "," in number and "." in number:
        if number.rfind(",") > number.rfind("."):
            number = number.replace(".", "").replace(",", ".")
        else:
            number = number.replace(",", "")
    elif "," in number:
        parts = number.split(",")
        number = number.replace(",", ".") if len(parts[-1]) == 2 else number.replace(",", "")
    elif number.count(".") > 1:
        parts = number.split(".")
        number = "".join(parts[:-1]) + "." + parts[-1]

    try:
        return Decimal(number).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


_EXTRACT_PRODUCTS_JS = r"""
() => {
  const pricePattern = /(?:(?:USD|EUR|GBP|AZN|CAD|AUD)\s*)?[$€£₼]?\s*\d{1,3}(?:[,\s.]\d{3})*(?:[,.]\d{2})?|\d+(?:[,.]\d{2})?\s*(?:USD|EUR|GBP|AZN|CAD|AUD|₼|€|£|\$)/i;
  const containerSelector = [
    'article',
    'li',
    '[data-testid*="product" i]',
    '[data-component-type*="product" i]',
    '[class*="product" i]',
    '[class*="item" i]',
    '[class*="card" i]',
    '[class*="tile" i]'
  ].join(',');

  const clean = (value) => (value || '').replace(/\s+/g, ' ').trim();

  const titleFrom = (element) => {
    const selectors = [
      'h1', 'h2', 'h3', 'h4',
      '[class*="title" i]',
      '[class*="name" i]',
      '[data-testid*="title" i]',
      '[data-testid*="name" i]',
      'a[title]',
      'img[alt]'
    ];

    for (const selector of selectors) {
      const node = element.querySelector(selector);
      if (!node) continue;
      const candidate = clean(node.getAttribute('title') || node.getAttribute('alt') || node.innerText || node.textContent);
      if (candidate && candidate.length >= 3 && !pricePattern.test(candidate)) {
        return candidate.slice(0, 240);
      }
    }

    const lines = clean(element.innerText || element.textContent)
      .split(/(?<=[.!?])\s+|\n/)
      .map(clean)
      .filter(Boolean);

    for (const line of lines) {
      if (line.length >= 8 && line.length <= 240 && !pricePattern.test(line)) {
        return line;
      }
    }
    return '';
  };

  const priceFrom = (element) => {
    const selectors = [
      '[class*="price" i]',
      '[data-testid*="price" i]',
      '[aria-label*="price" i]',
      '[itemprop="price"]',
      'meta[itemprop="price"]'
    ];

    for (const selector of selectors) {
      const node = element.querySelector(selector);
      if (!node) continue;
      const candidate = clean(node.getAttribute('content') || node.getAttribute('aria-label') || node.innerText || node.textContent);
      const match = candidate.match(pricePattern);
      if (match) return match[0];
    }

    const text = clean(element.innerText || element.textContent);
    const match = text.match(pricePattern);
    return match ? match[0] : '';
  };

  const urlFrom = (element) => {
    const link = element.matches('a[href]') ? element : element.querySelector('a[href]');
    return link ? link.href : '';
  };

  const candidates = Array.from(document.querySelectorAll(containerSelector));
  const products = [];
  const seen = new Set();

  for (const element of candidates) {
    const text = clean(element.innerText || element.textContent);
    if (!text || text.length < 8 || text.length > 3000) continue;

    const price = priceFrom(element);
    if (!price) continue;

    const title = titleFrom(element);
    const url = urlFrom(element);
    if (!title || (!url && title.length < 12)) continue;

    const key = `${url || title}|${price}`;
    if (seen.has(key)) continue;
    seen.add(key);
    products.push({ title, price, url });
  }

  return products;
}
"""
