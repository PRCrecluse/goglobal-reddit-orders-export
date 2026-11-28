#!/usr/bin/env python3
"""Write an offline Markdown delivery report from one or two managed order CSV exports."""

import argparse
from collections import Counter
import csv
from pathlib import Path
import re
from urllib.parse import urlsplit

from export_orders import FIELDS

def read_csv(path):
    orders = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
            raise ValueError(f"Expected GoGlobal order export columns in {path}")
        for line, row in enumerate(reader, 2):
            if any(row[field] is None for field in FIELDS):
                raise ValueError(f"Missing field in row {line} of {path}")
            order_id = row["id"].strip()
            if not order_id or order_id in orders:
                raise ValueError(f"Missing or duplicate order ID in row {line} of {path}")
            if row["type"] not in {"post", "comment"}:
                raise ValueError(f"Unexpected type in row {line} of {path}")
            orders[order_id] = row
    return orders

def markdown(value):
    value = " ".join(value.split())
    return re.sub(r"([\\`*_[\]<>|#&])", r"\\\1", value)

def status(row):
    return row["status"].strip().lower() or "unknown"

def delivery_url(value):
    try:
        parts = urlsplit(value.strip())
    except ValueError:
        return None
    hosts = {"reddit.com", "www.reddit.com", "old.reddit.com", "redd.it", "www.redd.it"}
    if parts.scheme != "https" or parts.netloc.lower() not in hosts:
        return None
    if parts.netloc.lower() in {"redd.it", "www.redd.it"}:
        pattern = r"/[a-zA-Z0-9]+/?"
    else:
        pattern = r"/(?:r/[A-Za-z0-9_]+/)?comments/[A-Za-z0-9]+(?:/[A-Za-z0-9_%-]+)*/?"
    if not re.fullmatch(pattern, parts.path):
        return None
    return f"https://{parts.netloc.lower()}{parts.path}"

def render(current, previous=None):
    counts = Counter(status(row) for row in current.values())
    types = Counter(row["type"] for row in current.values())
    completed = [(key, delivery_url(row["redditUrl"])) for key, row in current.items() if status(row) == "completed"]
    linked = [(key, link) for key, link in completed if link]
    missing = [key for key, link in completed if not link]
    lines = [
        "# GoGlobal managed Reddit delivery report", "",
        f"- Orders in the current CSV: **{len(current)}** (posts: {types['post']}, comments: {types['comment']})",
        f"- Completed orders with a Reddit URL: **{len(linked)} of {len(completed)}**",
        f"- Completed orders without a usable Reddit URL: **{len(missing)}**", "",
        "A completed status describes fulfillment. Check linked Reddit pages as a reader to verify current availability.", "",
        "## Status totals", "", "| Status | Orders |", "| --- | ---: |",
    ]
    lines += [f"| {markdown(name)} | {total} |" for name, total in sorted(counts.items())]
    if not counts:
        lines += ["| — | 0 |"]
    if previous is not None:
        changed = [key for key in current.keys() & previous.keys() if status(current[key]) != status(previous[key])]
        new = current.keys() - previous.keys()
        absent = previous.keys() - current.keys()
        lines += ["", "## Changes from the previous CSV", "",
                  f"- Newly observed order IDs: **{len(new)}**",
                  f"- Previous IDs absent from this CSV: **{len(absent)}**",
                  f"- Status changes for matching order IDs: **{len(changed)}**", "",
                  "Compare exports from the same account and scope. An absent ID may reflect a scope or data change.",
                  "", "| Order ID | Previous status | Current status |", "| --- | --- | --- |"]
        lines += [f"| {markdown(key)} | {markdown(status(previous[key]))} | {markdown(status(current[key]))} |"
                  for key in sorted(changed)]
        if not changed:
            lines += ["| — | — | — |"]
    lines += ["", "## Delivery URLs to verify", ""]
    lines += [f"- Order {markdown(key)}: [open on Reddit](<{link}>)" for key, link in linked]
    if not linked:
        lines += ["No completed rows with a supported Reddit URL."]
    if missing:
        lines += ["", "Completed order IDs with missing or unsupported URLs: "
                  + ", ".join(markdown(key) for key in missing) + "."]
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path, help="Current order CSV export")
    parser.add_argument("--previous", type=Path, help="Earlier order CSV from the same account and scope")
    args = parser.parse_args()
    try:
        current = read_csv(args.current)
        previous = read_csv(args.previous) if args.previous else None
        print(render(current, previous), end="")
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
