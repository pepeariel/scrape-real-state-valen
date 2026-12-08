import argparse
from typing import Tuple, Optional

from src.utils.env import load_env


def parse_args() -> argparse.Namespace:
    env = load_env()

    parser = argparse.ArgumentParser(description="Scrape vivareal listings")
    parser.add_argument("-n", type=int, default=None, metavar="PAGES",
                        help="Max pages to scrape (default: all)")
    parser.add_argument("--start-page", type=int, default=1, metavar="PAGE",
                        help="Page number to start from (default: 1)")
    parser.add_argument("--pages", default=None, metavar="RANGE",
                        help="Page range, e.g. 70-75 (overrides -n and --start-page)")
    parser.add_argument("--state", default="santa-catarina", metavar="STATE",
                        help="State slug in URL (default: santa-catarina)")
    parser.add_argument("--city", default="balneario-camboriu", metavar="CITY",
                        help="City slug in URL (default: balneario-camboriu)")
    parser.add_argument("--cookies", default=None, metavar="FILE",
                        help="Browser-exported cookies JSON")

    s3 = parser.add_argument_group("S3 upload (reads .env by default)")
    s3.add_argument("--s3-bucket",  default=env.get("S3_BUCKET"),      metavar="BUCKET")
    s3.add_argument("--aws-key",    default=env.get("AWS_ACCESS_KEY_ID"), metavar="KEY")
    s3.add_argument("--aws-secret", default=env.get("AWS_SECRET_ACCESS_KEY"), metavar="SECRET")

    bd = parser.add_argument_group("Bright Data proxy (reads .env by default)")
    bd.add_argument("--proxy-user",    default=env.get("BRIGHT_DATA_USERNAME"), metavar="USER")
    bd.add_argument("--proxy-pass",    default=env.get("BRIGHT_DATA_PASSWORD"), metavar="PASS")
    bd.add_argument("--proxy-host",    default=env.get("BRIGHT_DATA_HOST", "brd.superproxy.io"), metavar="HOST")
    bd.add_argument("--proxy-port",    default=env.get("BRIGHT_DATA_PORT", "33335"), metavar="PORT")
    bd.add_argument("--proxy-country", default="br", metavar="CC")

    args = parser.parse_args()

    if args.pages:
        parts = args.pages.split("-")
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            parser.error("--pages must be in format START-END, e.g. 70-75")
        args.start_page = int(parts[0])
        args.n = int(parts[1])

    return args
