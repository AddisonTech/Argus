from __future__ import annotations
import asyncio
from collections import deque
from datetime import datetime, timezone
from typing import Awaitable, Callable, Dict

import httpx

from .config import Config
from .detector import AnomalyEvent, Detector
from . import db


class Collector:
    def __init__(
        self,
        cfg: Config,
        on_reading: Callable[[int, float, str], Awaitable[None]],
        on_anomaly: Callable[[AnomalyEvent], Awaitable[None]],
    ) -> None:
        self._cfg = cfg
        self._detector = Detector(cfg)
        self._on_reading = on_reading
        self._on_anomaly = on_anomaly
        self._history: Dict[int, deque] = {
            r.address: deque(maxlen=cfg.detection.window * 3)
            for r in cfg.registers
        }
        self._running = False

    async def run(self) -> None:
        self._running = True
        async with httpx.AsyncClient(timeout=10.0) as client:
            while self._running:
                await self._poll(client)
                await asyncio.sleep(self._cfg.modbridge.poll_interval)

    async def _poll(self, client: httpx.AsyncClient) -> None:
        try:
            resp = await client.get(f"{self._cfg.modbridge.url}/registers")
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:
            print(f"  collector: ModBridge unreachable -- {exc}")
            return

        ts = datetime.now(timezone.utc).isoformat()
        register_data: dict = payload.get("registers", {})

        for reg in self._cfg.registers:
            raw = register_data.get(str(reg.address))
            if raw is None:
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue

            await db.insert_reading(self._cfg.database.path, reg.address, value, ts)
            self._history[reg.address].append(value)
            await self._on_reading(reg.address, value, ts)

            history = list(self._history[reg.address])
            anomaly = self._detector.check(reg.address, value, history)
            if anomaly:
                await self._on_anomaly(anomaly)

    def stop(self) -> None:
        self._running = False
