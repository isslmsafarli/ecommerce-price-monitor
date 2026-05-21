from __future__ import annotations

import argparse
from pathlib import Path

from .compare import biggest_drop, biggest_increase, detect_changes
from .models import Change
from .scraper import scrape_products
from .storage import append_history, load_latest_snapshot, save_latest_snapshot, write_changes


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "snapshot":
        run_snapshot(args)
    elif args.command == "check":
        run_check(args)
    else:
        parser.print_help()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Monitor prices on public e-commerce listing pages.")
    parser.add_argument("--data-dir", default="data", type=Path, help="Directory for CSV history and snapshots.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot = subparsers.add_parser("snapshot", help="Save the first/current product snapshot for a category page.")
    add_scrape_arguments(snapshot)

    check = subparsers.add_parser("check", help="Scrape again and compare against the previous snapshot.")
    add_scrape_arguments(check)

    return parser


def add_scrape_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("url", help="Public product listing/category page URL.")
    parser.add_argument("--category", help="Override category name saved in CSV output.")
    parser.add_argument("--limit", type=int, help="Maximum number of products to track.")
    parser.add_argument("--timeout-ms", type=int, default=30000, help="Page load timeout in milliseconds.")


def run_snapshot(args: argparse.Namespace) -> None:
    products = scrape_products(
        args.url,
        category=args.category,
        limit=args.limit,
        timeout_ms=args.timeout_ms,
    )
    append_history(args.data_dir, products)
    save_latest_snapshot(args.data_dir, args.url, products)

    print(f"Products tracked: {len(products)}")
    print("Prices changed since last run: 0")
    print("Biggest price drop: none")
    print("Biggest price increase: none")
    print(f"Saved price history to: {args.data_dir / 'price_history.csv'}")


def run_check(args: argparse.Namespace) -> None:
    previous = load_latest_snapshot(args.data_dir, args.url)
    products = scrape_products(
        args.url,
        category=args.category,
        limit=args.limit,
        timeout_ms=args.timeout_ms,
    )
    changes = detect_changes(previous, products)

    append_history(args.data_dir, products)
    save_latest_snapshot(args.data_dir, args.url, products)
    write_changes(args.data_dir, changes)

    print(f"Products tracked: {len(products)}")
    print(f"Prices changed since last run: {count_price_changes(changes)}")
    print(f"Biggest price drop: {format_change(biggest_drop(changes))}")
    print(f"Biggest price increase: {format_change(biggest_increase(changes))}")
    print(f"Saved changes log to: {args.data_dir / 'price_changes.csv'}")


def count_price_changes(changes: list[Change]) -> int:
    return sum(1 for change in changes if change.direction in {"up", "down"})


def format_change(change: Change | None) -> str:
    if change is None or change.change_amount is None:
        return "none"
    return f"{change.title} ({change.change_amount})"


if __name__ == "__main__":
    main()
