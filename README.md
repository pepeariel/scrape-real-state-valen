# scrape-retail-valen

Scrapes real estate listings from [Viva Real](https://www.vivareal.com.br/), stores them in a local DuckDB database, and uploads raw files to S3.

## What it does

1. Opens the Viva Real listings page for a given state/city using a headless Chromium browser
2. Extracts property data (price, bedrooms, area, address, etc.) from the page's JSON-LD metadata
3. Saves each page's raw HTML and JSON to temporary local files
4. Uploads both files to S3 (`{state}/{city}/html/` and `{state}/{city}/json/`)
5. Inserts new properties into a local DuckDB database (deduplicates by property ID)
6. Deletes the temporary files

## Stack

| Tool | Purpose |
|---|---|
| [Playwright](https://playwright.dev/python/) | Headless Chromium browser — renders JS/React pages |
| [playwright-stealth](https://github.com/Granitosaurus/playwright-stealth) | Patches fingerprinting vectors to avoid bot detection |
| [DuckDB](https://duckdb.org/) | Local analytical database for storing scraped properties |
| [boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html) | AWS SDK — uploads raw files to S3 |
| [uv](https://github.com/astral-sh/uv) | Python package/venv manager |

## Project structure

```
scrape-retail-valen/
├── main.py             ← entry point: parse args → run()
├── storage.py          ← S3 upload helper (boto3)
├── .env                ← credentials (proxy, AWS, S3 bucket)
├── src/
│   ├── db.py           ← DuckDB schema + upsert logic
│   ├── scraper/
│   │   ├── args.py     ← CLI argument parser
│   │   ├── browser.py  ← Playwright context factory + resource blocker
│   │   ├── extractor.py← JSON-LD parser + per-page property extractor
│   │   ├── proxy.py    ← Bright Data proxy config + session rotation
│   │   └── runner.py   ← main async scrape loop
│   ├── utils/
│   │   ├── cookies.py  ← browser cookie file loader
│   │   ├── env.py      ← .env file parser
│   │   └── logging.py  ← logging setup (stdout + file)
│   └── docs/
│       └── scraper.md  ← module-level documentation
└── output/
    ├── tmp_html/       ← temporary HTML per page (deleted after S3 upload)
    ├── tmp_json/       ← temporary JSON per page (deleted after S3 upload)
    ├── scraper.log     ← run log
    └── properties.db   ← DuckDB database
```

## Setup

```bash
uv sync
uv run playwright install chromium
```

## Configuration

Create a `.env` file in the project root:

```
BRIGHT_DATA_HOST=brd.superproxy.io
BRIGHT_DATA_PORT=33335
BRIGHT_DATA_USERNAME=brd-customer-...
BRIGHT_DATA_PASSWORD=...

S3_BUCKET=my-bucket
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
```

All credentials are optional — the scraper runs without a proxy or S3 bucket, just without those features.

## Usage

```bash
uv run python main.py --state santa-catarina --city itapema -n 50
```

Scrape a specific page range:

```bash
uv run python main.py --state santa-catarina --city itapema --pages 70-75
```

Resume from a specific page:

```bash
uv run python main.py --state santa-catarina --city itapema --start-page 20 -n 50
```

## CLI options

| Flag | Default | Description |
|---|---|---|
| `--pages` | — | Page range to scrape, e.g. `70-75` (overrides `-n` and `--start-page`) |
| `-n` | all | Max page number to scrape |
| `--start-page` | `1` | Page to start from |
| `--state` | `santa-catarina` | State slug as it appears in the URL |
| `--city` | `balneario-camboriu` | City slug as it appears in the URL |
| `--s3-bucket` | `.env` | S3 bucket name (S3 prefix is derived as `state/city`) |
| `--aws-key` | `.env` | AWS access key ID |
| `--aws-secret` | `.env` | AWS secret access key |
| `--proxy-user` | `.env` | Bright Data username |
| `--proxy-pass` | `.env` | Bright Data password |
| `--proxy-host` | `brd.superproxy.io` | Proxy host |
| `--proxy-port` | `33335` | Proxy port |
| `--proxy-country` | `br` | Exit-node country code |
| `--cookies` | — | Browser-exported cookies JSON file |

## Querying the database

```bash
duckdb output/properties.db
```

```sql
SELECT COUNT(*) FROM properties;

SELECT name, address, price, bedrooms, area_m2
FROM properties
WHERE price BETWEEN 500000 AND 2000000
ORDER BY price;
```

## Anti-bot measures

- **playwright-stealth** — patches fingerprinting vectors (webdriver flag, navigator plugins, etc.)
- **Bright Data residential proxy** — rotates exit IP every 5 pages
- **Bot-block retry** — on Cloudflare detection, rotates proxy and retries up to 3 times
- **Random delays** — human-like pauses between pages (8–15s)
- **Realistic browser context** — Brazilian locale, São Paulo timezone, real user-agent
- **Resource blocking** — aborts font/media requests to reduce bandwidth and fingerprinting
