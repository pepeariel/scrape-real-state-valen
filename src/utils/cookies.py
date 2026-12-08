import json


_SAME_SITE_MAP = {
    "strict": "Strict",
    "lax": "Lax",
    "none": "None",
    "no_restriction": "None",
    "unspecified": "Lax",
}


def load_cookies(path: str) -> list:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    cookies = []
    for c in raw:
        cookie = {
            "name":   c["name"],
            "value":  c["value"],
            "domain": c.get("domain", ".vivareal.com.br"),
            "path":   c.get("path", "/"),
        }
        if "httpOnly" in c:
            cookie["httpOnly"] = c["httpOnly"]
        if "secure" in c:
            cookie["secure"] = c["secure"]
        ss = _SAME_SITE_MAP.get(str(c.get("sameSite", "")).lower())
        if ss:
            cookie["sameSite"] = ss
        if c.get("expirationDate"):
            cookie["expires"] = int(c["expirationDate"])
        cookies.append(cookie)
    return cookies
