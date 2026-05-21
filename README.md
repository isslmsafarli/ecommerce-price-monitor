# E-commerce Price Monitor

A Playwright-based command line tool that monitors prices on public e-commerce category/listing pages. It saves product snapshots, keeps a `price_history.csv`, and compares later runs against the previous snapshot to report price increases, price drops, new items, and removed items.

This works on public product listing pages that do not require login. Playwright is used because many e-commerce sites block simple HTTP requests or render product cards with JavaScript.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .
playwright install chromium
```

On macOS/Linux, activate the virtual environment with:

```bash
source .venv/bin/activate
```

## Two-command workflow

### 1. Save the first snapshot

```bash
price-monitor snapshot "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"
```

This creates:

- `data/price_history.csv`
- `data/snapshots/<page-id>_latest_snapshot.csv`

Each history row contains:

```csv
product_title,price,url,category,timestamp
```

Example output:

```text
Products tracked: 11
Prices changed since last run: 0
Biggest price drop: none
Biggest price increase: none
Saved price history to: data\price_history.csv
```

### 2. Run again later and detect changes

```bash
price-monitor check "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"
```

This scrapes the page again, compares the new result to the previous snapshot, updates `price_history.csv`, and writes:

```text
data/price_changes.csv
```

Each changes row contains:

```csv
product_title,old_price,new_price,change_amount,percent_change,direction,timestamp
```

`direction` can be:

- `up`
- `down`
- `new`
- `removed`

Example output after a later run:

```text
Products tracked: 11
Prices changed since last run: 3
Biggest price drop: It's Only the Himalayas (-5.00)
Biggest price increase: Full Moon over Noah's Ark (3.25)
Saved changes log to: data\price_changes.csv
```

Example `price_changes.csv`:

```csv
product_title,old_price,new_price,change_amount,percent_change,direction,timestamp
It's Only the Himalayas,45.17,40.17,-5.00,-11.07,down,2026-05-21T14:30:00+00:00
Full Moon over Noah's Ark,49.43,52.68,3.25,6.57,up,2026-05-21T14:30:00+00:00
New Travel Guide,,18.99,,,new,2026-05-21T14:30:00+00:00
Retired Travel Book,22.00,,,,removed,2026-05-21T14:30:00+00:00
```

## Options

Limit the number of products:

```bash
price-monitor snapshot "https://example.com/category/laptops" --limit 50
```

Override the category name saved in CSV:

```bash
price-monitor check "https://example.com/category/laptops" --category laptops
```

Use a custom data directory:

```bash
price-monitor --data-dir monitor-data snapshot "https://example.com/category/laptops"
price-monitor --data-dir monitor-data check "https://example.com/category/laptops"
```

## Notes

The scraper uses common product-card patterns such as product/item/card containers, title/name fields, links, and price labels. It is designed to work across many public listing pages, but sites with unusual markup, aggressive bot protection, login requirements, or hidden prices may need custom selectors in a future version.
