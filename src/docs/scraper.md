# Scraper Module

Scrapes real estate listings from Viva Real and stores them in DuckDB and S3.

## Entry point

```
uv run python main.py --state santa-catarina --city itapema --pages 1-50
```

## Module layout

```
src/
  utils/
    env.py       — .env file parser (no external deps)
    logging.py   — logging setup (stdout + file)
    cookies.py   — browser cookie file loader
  scraper/
    args.py      — CLI argument parser (argparse)
    proxy.py     — Bright Data proxy config and session ID generation
    browser.py   — Playwright browser context factory + resource blocker
    extractor.py — JSON-LD parser and per-page property extractor
    runner.py    — main async scrape loop
  docs/
    scraper.md   — this file
db.py            — DuckDB connection and upsert logic
storage.py       — S3 upload helper (boto3)
main.py          — entry point: parse args → run()
```

## Data flow per page

1. Navigate to page with Playwright (stealth + Bright Data proxy)
2. Save raw HTML to `output/tmp_html/` and upload to `s3://{bucket}/{state}/{city}/html/`
3. Extract listings from JSON-LD `<script>` tags
4. Save JSON to `output/tmp_json/` and upload to `s3://{bucket}/{state}/{city}/json/`
5. Upsert properties into DuckDB (`output/properties.duckdb`)
6. Delete local temp files

## Bot-block handling

If Cloudflare blocks a page, the scraper rotates the Bright Data proxy session and retries
up to `BOT_RETRY_LIMIT` (3) times before stopping.

## Proxy rotation

A new Bright Data session (fresh residential IP) is created every `ROTATE_EVERY_PAGES` (5) pages
to reduce fingerprinting risk.

## Configuration

All credentials are read from `.env`:

| Key | Description |
|-----|-------------|
| `BRIGHT_DATA_HOST` | Proxy host |
| `BRIGHT_DATA_PORT` | Proxy port |
| `BRIGHT_DATA_USERNAME` | Bright Data username |
| `BRIGHT_DATA_PASSWORD` | Bright Data password |
| `S3_BUCKET` | S3 bucket name |
| `AWS_ACCESS_KEY_ID` | AWS access key |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key |
