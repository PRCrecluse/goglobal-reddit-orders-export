#!/usr/bin/env python3
"""Export managed Reddit post and comment orders from the GoGlobal order API."""

import argparse
import csv
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlencode

from goglobal_http import APIError, data_from, request

FIELDS = ("id", "type", "status", "targetSubreddit", "createdAt", "redditUrl")

def collect(fetch, page_size, max_pages):
    orders = {}
    expected_total = None
    for page in range(1, max_pages + 1):
        data = fetch(page, page_size)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise APIError("Expected paginated data.items")
        paging = data.get("pagination")
        if (not isinstance(paging, dict) or paging.get("page") != page
                or type(paging.get("hasNextPage")) is not bool):
            raise APIError(f"Inconsistent pagination on page {page}")
        total = paging.get("total")
        if type(total) is not int or total < 0 or (expected_total is not None and total != expected_total):
            raise APIError("Order count changed during pagination")
        expected_total = total
        for order in data["items"]:
            if not isinstance(order, dict) or type(order.get("id")) not in (int, str) or not str(order["id"]):
                raise APIError(f"Missing order ID on page {page}")
            identity = str(order["id"])
            if identity in orders:
                raise APIError("Duplicate ID during pagination. Retry against a stable order list.")
            orders[identity] = order
        if not paging["hasNextPage"]:
            if len(orders) != expected_total:
                raise APIError(f"Collected {len(orders)} of {expected_total} orders")
            return [order for order in orders.values() if order.get("type") in {"post", "comment"}]
    raise APIError(f"Reached the {max_pages}-page limit before the final page")

def spreadsheet_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value

def write_csv(path, orders):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", delete=False,
                                         dir=path.parent, prefix=".goglobal-") as stream:
            tmp = Path(stream.name)
            writer = csv.writer(stream)
            writer.writerow(FIELDS)
            writer.writerows([spreadsheet_cell(order.get(field)) for field in FIELDS] for order in orders)
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--page-size", type=int, default=20, choices=range(1, 101), metavar="1–100")
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--demo", action="store_true", help="Process two synthetic pages offline.")
    args = parser.parse_args()
    if args.max_pages < 1:
        parser.error("--max-pages must be positive")
    try:
        if args.demo:
            path = Path(__file__).with_name("demo_pages.json")
            pages = json.loads(path.read_text(encoding="utf-8"))
            def fetch(page, _page_size):
                return data_from(pages[page - 1])
        else:
            key = os.environ.get("GOGLOBAL_ORDER_READ_KEY")
            if not key:
                parser.error("Set GOGLOBAL_ORDER_READ_KEY for a live export or use --demo.")
            def fetch(page, page_size):
                query = urlencode({"page": page, "pageSize": page_size})
                return request(f"/api/v1/orders?{query}", key)
        orders = collect(fetch, args.page_size, args.max_pages)
        write_csv(args.output, orders)
        print(f"Wrote {len(orders)} {'synthetic ' if args.demo else ''}post and comment orders to {args.output}")
    except (APIError, OSError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
