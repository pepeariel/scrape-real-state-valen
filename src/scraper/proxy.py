import random
from typing import Optional


def new_session_id() -> str:
    return str(random.randint(10_000_000, 99_999_999))


def build_proxy_config(user: str, password: str, host: str, port: str,
                       country: str, session_id: Optional[str] = None) -> dict:
    """
    Build a Bright Data proxy dict for Playwright.
    Changing session_id forces Bright Data to assign a fresh residential IP.
    """
    username = user
    if country:
        username += f"-country-{country}"
    if session_id:
        username += f"-session-{session_id}"
    return {
        "server":   f"http://{host}:{port}",
        "username": username,
        "password": password,
    }
