# GoGlobal Reddit Orders Export

Export readable managed Reddit post and comment orders to CSV with one row per order ID. The exporter checks the server’s pagination and reported total, and replaces the output only after the entire read succeeds.

**[Export guide](https://www.goglobal.to/guides/export-reddit-orders-to-csv)** · **[List orders API](https://www.goglobal.to/docs/api#list-orders)** · **[API repository](https://github.com/PRCrecluse/goglobal-api)**

## Try with synthetic data

```sh
python3 export_orders.py --demo --output demo-orders.csv
```

The fixture has two pages with four total records. The export contains three post or comment records. It keeps the status of each order and leaves an unavailable delivery URL blank.

## Read orders from your account

Use Python 3.10 or newer. Load a key with `order:read` into `GOGLOBAL_ORDER_READ_KEY`. Run:

```sh
python3 export_orders.py --page-size 20 --max-pages 100 --output reddit-orders.csv
```

The columns are `id`, `type`, `status`, `targetSubreddit`, `createdAt`, and `redditUrl`. The script only calls `GET /api/v1/orders`. It stops with an error if IDs repeat, the total changes, records are missing, the response is inconsistent or the configured page limit is reached. Run it while the order list is stable. To check a delivered post’s current public visibility, open its returned Reddit URL separately.

Live authenticated requests require your key. The sample uses synthetic records and zero network requests.

## Summarize fulfillment and compare snapshots

Turn the CSV into a Markdown report you can read or share. It tallies outcomes, lists completed orders with Reddit links to check, and calls out completed orders that lack a usable delivery link.

```sh
python3 report_orders.py demo-orders.csv --previous examples/previous-orders.csv > delivery-report.md
```

The [synthetic sample report](examples/delivery-report.md) reconciles three rows with the exported statuses.

To compare two exports from the same account and scope:

```sh
python3 report_orders.py reddit-orders.csv --previous last-week.csv > delivery-report.md
```

The report reconciles records by order ID. It lists changed statuses and counts newly observed or absent IDs. Generate it locally from your downloads. Verify a linked Reddit page separately before reporting its public availability.
