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
