from __future__ import annotations
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiosqlite

_CREATE_READINGS = """
CREATE TABLE IF NOT EXISTS readings (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    address   INTEGER NOT NULL,
    value     REAL    NOT NULL,
    timestamp TEXT    NOT NULL
)
"""

_CREATE_READINGS_IDX = """
CREATE INDEX IF NOT EXISTS idx_readings_addr_ts
ON readings (address, timestamp)
"""

_CREATE_ANOMALIES = """
CREATE TABLE IF NOT EXISTS anomalies (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp          TEXT NOT NULL,
    address            INTEGER NOT NULL,
    name               TEXT NOT NULL,
    method             TEXT NOT NULL,
    severity           TEXT NOT NULL,
    value              REAL NOT NULL,
    baseline_mean      REAL,
    baseline_stddev    REAL,
    sigma_score        REAL,
    cusum_score        REAL,
    roc_value          REAL,
    diagnosis          TEXT,
    recommended_action TEXT
)
"""


async def init(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(path) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute(_CREATE_READINGS)
        await db.execute(_CREATE_READINGS_IDX)
        await db.execute(_CREATE_ANOMALIES)
        await db.commit()


async def insert_reading(path: str, address: int, value: float, timestamp: str) -> None:
    async with aiosqlite.connect(path) as db:
        await db.execute(
            "INSERT INTO readings (address, value, timestamp) VALUES (?, ?, ?)",
            (address, value, timestamp),
        )
        await db.commit()


async def get_readings(path: str, address: int, limit: int = 500) -> List[Dict]:
    async with aiosqlite.connect(path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT value, timestamp FROM readings
               WHERE address = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (address, limit),
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in reversed(rows)]


async def insert_anomaly(path: str, evt: Dict[str, Any]) -> int:
    async with aiosqlite.connect(path) as db:
        cur = await db.execute(
            """INSERT INTO anomalies
               (timestamp, address, name, method, severity, value,
                baseline_mean, baseline_stddev, sigma_score, cusum_score,
                roc_value, diagnosis, recommended_action)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                evt["timestamp"], evt["address"], evt["name"],
                evt["method"], evt["severity"], evt["value"],
                evt.get("baseline_mean"), evt.get("baseline_stddev"),
                evt.get("sigma_score"), evt.get("cusum_score"),
                evt.get("roc_value"), evt.get("diagnosis"),
                evt.get("recommended_action"),
            ),
        )
        await db.commit()
        return cur.lastrowid


async def get_anomalies(path: str, limit: int = 100) -> List[Dict]:
    async with aiosqlite.connect(path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM anomalies ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def get_anomaly(path: str, anomaly_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM anomalies WHERE id = ?",
            (anomaly_id,),
        ) as cur:
            row = await cur.fetchone()
    return dict(row) if row else None
