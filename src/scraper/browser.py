import logging
from typing import Optional

from playwright.async_api import Browser, BrowserContext

from src.utils.cookies import load_cookies

log = logging.getLogger("scraper")


async def new_context(browser: Browser, proxy: Optional[dict],
                      cookies_file: Optional[str]) -> BrowserContext:
    context = await browser.new_context(
        viewport={"width": 1366, "height": 768},
        locale="pt-BR",
        timezone_id="America/Sao_Paulo",
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        extra_http_headers={"Accept-Language": "pt-BR,pt;q=0.9"},
        proxy=proxy,
        ignore_https_errors=True,
    )
    if cookies_file:
        try:
            await context.add_cookies(load_cookies(cookies_file))
            log.info("Injected cookies from %s", cookies_file)
        except Exception as e:
            log.warning("Cookie injection failed: %s", e)
    return context


async def block_resources(route, request):
    if request.resource_type in ("font", "media"):
        await route.abort()
    else:
        await route.continue_()
