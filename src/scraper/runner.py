import asyncio
import json
import logging
import random
import time
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, BrowserContext, Page
from playwright_stealth import Stealth

from src import storage as _storage
from src.db import get_conn, upsert
from src.scraper.browser import new_context, block_resources
from src.scraper.extractor import scrape_page, SEL_CARD
from src.scraper.proxy import build_proxy_config, new_session_id

log = logging.getLogger("scraper")

VIVAREAL_HOST = "https://www.vivareal.com.br"
BASE_URL      = f"{VIVAREAL_HOST}/venda/{{state}}/{{city}}/"
TEMP_HTML_DIR = Path("output/tmp_html")
TEMP_JSON_DIR = Path("output/tmp_json")

DELAY_BETWEEN_PAGES = (8, 15)
ROTATE_EVERY_PAGES  = 5
BOT_RETRY_LIMIT     = 3

SEL_NEXT_PAGE = "a[aria-label='próxima página']"

BOT_SIGNALS = [
    "just a moment", "cf-challenge",
    "please verify you are a human",
    "enable javascript and cookies",
    "attention required",
]


def _to_absolute_url(href: Optional[str]) -> Optional[str]:
    if href and href.startswith("/"):
        return VIVAREAL_HOST + href
    return href


async def _fresh_page(context: BrowserContext) -> Page:
    page = await context.new_page()
    await Stealth().apply_stealth_async(page)
    await page.route("**/*", block_resources)
    return page


async def run(max_pages: Optional[int], start_page: int, cookies_file: Optional[str],
              proxy_user: Optional[str], proxy_pass: Optional[str],
              proxy_host: str, proxy_port: str, proxy_country: str,
              state: str = "santa-catarina", city: str = "balneario-camboriu",
              s3_bucket: Optional[str] = None,
              aws_key: Optional[str] = None, aws_secret: Optional[str] = None):

    base_url  = BASE_URL.format(state=state, city=city)
    s3_prefix = f"{state}/{city}"
    TEMP_HTML_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_JSON_DIR.mkdir(parents=True, exist_ok=True)

    db_conn   = get_conn()
    s3        = _storage.get_client(aws_key, aws_secret) if s3_bucket else None
    use_proxy = bool(proxy_user and proxy_pass)
    total        = 0
    current_page = start_page

    if use_proxy:
        log.info("Bright Data proxy enabled — %s:%s  country=%s  rotate every %d pages",
                 proxy_host, proxy_port, proxy_country, ROTATE_EVERY_PAGES)
    else:
        log.info("No proxy configured — direct connection")
    log.info("Starting scraper (max_pages=%s)", max_pages or "all")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--ignore-certificate-errors",
            ],
        )

        async def make_context(session_id: Optional[str]) -> BrowserContext:
            proxy = None
            if use_proxy:
                proxy = build_proxy_config(proxy_user, proxy_pass, proxy_host,
                                           proxy_port, proxy_country, session_id)
                log.info("New proxy session — id=%s  username=%s", session_id, proxy["username"])
            return await new_context(browser, proxy, cookies_file)

        async def rotate_proxy(next_url: str) -> tuple[BrowserContext, Page]:
            nonlocal session_id
            await context.close()
            session_id  = new_session_id()
            new_ctx     = await make_context(session_id)
            new_pg      = await _fresh_page(new_ctx)
            await asyncio.sleep(random.uniform(2.0, 4.0))
            response = await new_pg.goto(next_url, wait_until="domcontentloaded", timeout=60_000)
            log.info("Post-rotation HTTP status: %s", response.status if response else "unknown")
            return new_ctx, new_pg

        session_id = new_session_id()
        context    = await make_context(session_id)
        page       = await _fresh_page(context)

        start_url = f"{base_url}?pagina={start_page}" if start_page > 1 else base_url
        try:
            response = await page.goto(start_url, wait_until="domcontentloaded", timeout=60_000)
            log.info("Initial HTTP status: %s  url=%s", response.status if response else "unknown", start_url)
            if start_page > 1:
                await page.wait_for_selector(SEL_CARD, timeout=60_000)
        except Exception as e:
            log.error("Initial navigation failed: %s", e)
            await browser.close()
            return

        bot_retries = 0
        while True:
            log.info("── Page %d ──────────────────────", current_page)
            log.info("URL: %s", page.url)

            html      = await page.content()
            ts        = int(time.time())
            html_file = TEMP_HTML_DIR / f"{state}-{city}-page{current_page:03d}-{ts}.html"
            html_file.write_text(html, encoding="utf-8")
            log.info("HTML saved → %s (%d bytes)", html_file.name, len(html))
            log.info("Page title: %r", await page.title())

            if s3 and s3_bucket:
                _storage.upload_file(s3, html_file, s3_bucket, f"{s3_prefix}/html/{html_file.name}")
            html_file.unlink(missing_ok=True)

            if any(signal in html.lower() for signal in BOT_SIGNALS):
                bot_retries += 1
                if bot_retries > BOT_RETRY_LIMIT:
                    log.error("Bot-block on page %d — exceeded %d retries, stopping.",
                              current_page, BOT_RETRY_LIMIT)
                    break
                log.warning("Bot-block on page %d — rotating proxy (attempt %d/%d)…",
                            current_page, bot_retries, BOT_RETRY_LIMIT)
                current_url = page.url or (
                    f"{base_url}?pagina={current_page}" if current_page > 1 else base_url
                )
                await asyncio.sleep(random.uniform(3.0, 6.0))
                try:
                    context, page = await rotate_proxy(current_url)
                except Exception as e:
                    log.error("Retry navigation failed: %s", e)
                    break
                continue

            bot_retries = 0
            await asyncio.sleep(random.uniform(1.5, 3.0))

            try:
                props = await scrape_page(page)
            except Exception as e:
                log.error("Scraping failed: %s", e)
                break

            if not props:
                log.info("No listings on page %d — done.", current_page)
                break

            json_file = TEMP_JSON_DIR / f"{state}-{city}-page{current_page:03d}-{ts}.json"
            json_file.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

            if s3 and s3_bucket:
                _storage.upload_file(s3, json_file, s3_bucket, f"{s3_prefix}/json/{json_file.name}")

            new_rows = upsert(db_conn, props)
            total += len(props)
            log.info("Page %d: %d props scraped, %d new rows in DB (total: %d)",
                     current_page, len(props), new_rows, total)

            json_file.unlink(missing_ok=True)

            if max_pages and current_page >= max_pages:
                log.info("Reached page limit (%d).", max_pages)
                break

            next_btn = await page.query_selector(SEL_NEXT_PAGE)
            if not next_btn:
                log.info("No next-page button — done.")
                break
            if await next_btn.get_attribute("disabled") is not None:
                log.info("Next-page button disabled — done.")
                break

            next_url = _to_absolute_url(await next_btn.get_attribute("href"))

            if use_proxy and current_page % ROTATE_EVERY_PAGES == 0:
                log.info("Rotating proxy session after page %d…", current_page)
                context, page = await rotate_proxy(next_url)
            else:
                await next_btn.scroll_into_view_if_needed()
                await asyncio.sleep(random.uniform(1.0, 2.5))
                try:
                    await next_btn.click(timeout=60_000)
                    await page.wait_for_load_state("domcontentloaded", timeout=60_000)
                    await page.wait_for_selector(SEL_CARD, timeout=60_000)
                except Exception as click_err:
                    log.warning("Click/nav timed out (%s) — falling back to goto", click_err)
                    if next_url:
                        try:
                            response = await page.goto(next_url, wait_until="domcontentloaded", timeout=60_000)
                            log.info("Fallback goto status: %s", response.status if response else "unknown")
                            await page.wait_for_selector(SEL_CARD, timeout=60_000)
                        except Exception as goto_err:
                            log.error("Fallback goto also failed (%s) — stopping.", goto_err)
                            break
                    else:
                        log.error("No fallback URL — stopping.")
                        break

            current_page += 1
            await asyncio.sleep(random.uniform(*DELAY_BETWEEN_PAGES))

        await context.close()
        await browser.close()

    db_conn.close()
    log.info("Done. %d total properties across %d pages.", total, current_page)
