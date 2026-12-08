import asyncio

from src.scraper.args import parse_args
from src.scraper.runner import run
from src.utils.logging import setup_logging


def main():
    setup_logging()
    args = parse_args()
    asyncio.run(run(
        max_pages=args.n,
        start_page=args.start_page,
        cookies_file=args.cookies,
        proxy_user=args.proxy_user,
        proxy_pass=args.proxy_pass,
        proxy_host=args.proxy_host,
        proxy_port=args.proxy_port,
        proxy_country=args.proxy_country,
        state=args.state,
        city=args.city,
        s3_bucket=args.s3_bucket,
        aws_key=args.aws_key,
        aws_secret=args.aws_secret,
    ))


if __name__ == "__main__":
    main()
