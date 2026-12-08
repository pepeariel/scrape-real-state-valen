import logging
from pathlib import Path


def setup_logging(log_dir: str = "output") -> logging.Logger:
    Path(log_dir).mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(f"{log_dir}/scraper.log", encoding="utf-8"),
        ],
    )
    return logging.getLogger("scraper")
