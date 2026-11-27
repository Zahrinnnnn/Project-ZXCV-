"""The only module that touches the database (SQLite).

Raw observations are stored as received, duplicates and bad rows included.
Checking them is validation's job. Times named *_epoch or time_msc are the
broker's server clock as MT5 reports it. No timezone offset is assumed.
"""

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS datasets (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('bars', 'ticks', 'quotes')),
    company TEXT NOT NULL,
    server TEXT NOT NULL,
    broker_symbol TEXT NOT NULL,
    canonical_symbol TEXT NOT NULL,
    timeframe TEXT,
    point REAL NOT NULL,
    digits INTEGER NOT NULL,
    broker_timezone TEXT NOT NULL,
    tz_verified INTEGER NOT NULL,
    collected_at_utc TEXT NOT NULL,
    source TEXT NOT NULL,
    start_epoch INTEGER,
    end_epoch INTEGER,
    row_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS bars (
    dataset_id INTEGER NOT NULL REFERENCES datasets(id),
    time_epoch INTEGER NOT NULL,
    open REAL, high REAL, low REAL, close REAL,
    tick_volume INTEGER, spread INTEGER, real_volume INTEGER
);
CREATE INDEX IF NOT EXISTS bars_by_dataset ON bars (dataset_id, time_epoch);
CREATE TABLE IF NOT EXISTS ticks (
    dataset_id INTEGER NOT NULL REFERENCES datasets(id),
    time_msc INTEGER NOT NULL,
    bid REAL, ask REAL, last REAL, volume INTEGER, flags INTEGER,
    received_utc TEXT
);
CREATE INDEX IF NOT EXISTS ticks_by_dataset ON ticks (dataset_id, time_msc);
"""


class Storage:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self) -> None:
        self.db.close()

    def create_dataset(self, *, kind, company, server, broker_symbol, canonical_symbol,
                       point, digits, broker_timezone, tz_verified, collected_at_utc,
                       timeframe=None, source="mt5") -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO datasets (kind, company, server, broker_symbol, canonical_symbol,"
                " timeframe, point, digits, broker_timezone, tz_verified, collected_at_utc, source)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (kind, company, server, broker_symbol, canonical_symbol, timeframe, point,
                 digits, broker_timezone, int(tz_verified), collected_at_utc, source),
            )
        return cur.lastrowid

    def add_bars(self, dataset_id: int, rows) -> None:
        """rows: (time_epoch, open, high, low, close, tick_volume, spread, real_volume)."""
        with self.db:
            self.db.executemany(
                "INSERT INTO bars VALUES (?,?,?,?,?,?,?,?,?)",
                ((dataset_id, *row) for row in rows),
            )
            self._refresh(dataset_id, "bars", "MIN(time_epoch)", "MAX(time_epoch)")

    def add_ticks(self, dataset_id: int, rows) -> None:
        """rows: (time_msc, bid, ask, last, volume, flags, received_utc or None)."""
        with self.db:
            self.db.executemany(
                "INSERT INTO ticks VALUES (?,?,?,?,?,?,?,?)",
                ((dataset_id, *row) for row in rows),
            )
            self._refresh(dataset_id, "ticks", "MIN(time_msc) / 1000", "MAX(time_msc) / 1000")

    def _refresh(self, dataset_id: int, table: str, first: str, last: str) -> None:
        # table, first and last are fixed strings from this module, never user input.
        self.db.execute(
            f"UPDATE datasets SET"
            f" row_count = (SELECT COUNT(*) FROM {table} WHERE dataset_id = :id),"
            f" start_epoch = (SELECT {first} FROM {table} WHERE dataset_id = :id),"
            f" end_epoch = (SELECT {last} FROM {table} WHERE dataset_id = :id)"
            f" WHERE id = :id",
            {"id": dataset_id},
        )

    # Rows come back in the order they were stored, so out-of-order data stays visible.
    def load_bars(self, dataset_id: int) -> list[tuple]:
        cur = self.db.execute(
            "SELECT time_epoch, open, high, low, close, tick_volume, spread, real_volume"
            " FROM bars WHERE dataset_id = ? ORDER BY rowid", (dataset_id,))
        return [tuple(r) for r in cur]

    def load_ticks(self, dataset_id: int) -> list[tuple]:
        cur = self.db.execute(
            "SELECT time_msc, bid, ask, last, volume, flags, received_utc"
            " FROM ticks WHERE dataset_id = ? ORDER BY rowid", (dataset_id,))
        return [tuple(r) for r in cur]

    def get_dataset(self, dataset_id: int) -> dict | None:
        row = self.db.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        return dict(row) if row else None

    def list_datasets(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM datasets ORDER BY id")]
