# Seed data

- `villages.json`: Hisar-district places used for the demo and the field run. Coordinates are approximate town centres (2 decimals, about 1 km).
- `farmers.json`: **demo personas only**, marked `"demo": true` with placeholder chat IDs. Real field-run farmers join through the Telegram bot's `/start` flow (#12) and are never committed to the repo.

Load with `python scripts/seed.py --stage dev` (idempotent; it never overwrites a village's learned `offsetC` unless you pass `--reset-offsets`).
