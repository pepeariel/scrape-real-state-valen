import json
import logging
import re
from typing import List

from playwright.async_api import Page

log = logging.getLogger("scraper")

SEL_CARD = "li[data-cy='rp-property-cd']"


def _parse_jsonld_item(item: dict) -> dict:
    addr = item.get("address", {})
    address = ", ".join(filter(None, [
        addr.get("streetAddress"),
        addr.get("addressLocality"),
        addr.get("addressRegion"),
    ])) or None
    offer     = item.get("offers", {})
    floor     = item.get("floorSize", {})
    images    = item.get("image", [])
    amenities = item.get("amenityFeature", [])
    garage_count = sum(1 for a in amenities if "garage" in a.get("value", "").lower())
    return {
        "id":            item.get("@id"),
        "name":          item.get("name"),
        "address":       address,
        "price":         offer.get("price") if offer else None,
        "bedrooms":      item.get("numberOfBedrooms"),
        "bathrooms":     item.get("numberOfBathroomsTotal"),
        "area_m2":       floor.get("value") if floor else None,
        "parking_spots": garage_count or None,
        "description":   item.get("description"),
        "url":           item.get("url"),
        "image":         images[0] if images else None,
    }


def extract_from_jsonld(html: str) -> List[dict]:
    blocks = re.findall(
        r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
        html, re.DOTALL
    )
    for raw in blocks:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if data.get("@type") == "ItemList" and "itemListElement" in data:
            return [_parse_jsonld_item(e["item"]) for e in data["itemListElement"] if "item" in e]
    return []


async def scrape_page(page: Page) -> List[dict]:
    await page.wait_for_selector(SEL_CARD, timeout=30_000)
    html = await page.content()
    results = extract_from_jsonld(html)
    log.info("Extracted %d properties from JSON-LD", len(results))
    return results
