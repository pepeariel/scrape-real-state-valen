"""
DuckDB layer for scraped properties.

Schema
------
properties (
    id              TEXT PRIMARY KEY,
    name            TEXT,
    address         TEXT,
    price           BIGINT,
    bedrooms        INTEGER,
    bathrooms       INTEGER,
    area_m2         DOUBLE,
    parking_spots   INTEGER,
    description     TEXT,
    url             TEXT,
    image           TEXT,
    scraped_at      TIMESTAMP DEFAULT now()
)
"""

import json
from pathlib import Path
from typing import List

import duckdb

DB_PATH = Path("output/properties.db")


def get_conn(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(DB_PATH), read_only=read_only)
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS properties (
            id            TEXT PRIMARY KEY,
            name          TEXT,
            address       TEXT,
            price         BIGINT,
            bedrooms      INTEGER,
            bathrooms     INTEGER,
            area_m2       DOUBLE,
            parking_spots INTEGER,
            description   TEXT,
            url           TEXT,
            image         TEXT,
            scraped_at    TIMESTAMP DEFAULT now()
        )
    """)


def upsert(conn: duckdb.DuckDBPyConnection, rows: List[dict]) -> int:
    """Insert rows, skipping duplicates by id. Returns number of new rows inserted."""
    if not rows:
        return 0

    valid = [r for r in rows if r.get("id")]
    if not valid:
        return 0

    existing = {
        row[0] for row in conn.execute("SELECT id FROM properties").fetchall()
    }
    new_rows = [r for r in valid if r["id"] not in existing]

    for row in new_rows:
        conn.execute("""
            INSERT INTO properties
                (id, name, address, price, bedrooms, bathrooms,
                 area_m2, parking_spots, description, url, image)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            row.get("id"),
            row.get("name"),
            row.get("address"),
            row.get("price"),
            row.get("bedrooms"),
            row.get("bathrooms"),
            row.get("area_m2"),
            row.get("parking_spots"),
            row.get("description"),
            row.get("url"),
            row.get("image"),
        ])
    return len(new_rows)


def import_json_dir(directory: Path = Path("output/raw_properties")) -> None:
    """Bulk-import all JSON files in a directory into the DB."""
    files = sorted(directory.glob("scrape-*.json"))
    if not files:
        print(f"No JSON files found in {directory}")
        return

    conn  = get_conn()
    total = 0
    for f in files:
        try:
            rows = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(rows, dict):
                rows = [rows]
            n = upsert(conn, rows)
            total += n
            print(f"  {f.name}: {n} new rows")
        except Exception as e:
            print(f"  {f.name}: ERROR — {e}")

    conn.close()
    print(f"\nDone. {total} new properties imported into {DB_PATH}")


if __name__ == "__main__":
    import_json_dir()
