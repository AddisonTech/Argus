from __future__ import annotations
import asyncio
import json
from contextlib import asynccontextmanager
from typing import Any, Dict, Set

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .analyst import Analyst
from .collector import Collector
from .config import Config, load as load_config
from .detector import AnomalyEvent
from .notifier import Notifier
from . import db

_cfg: Config | None = None
_connections: Set[WebSocket] = set()
_current: Dict[int, Dict[str, Any]] = {}


async def _broadcast(event_type: str, data: Any) -> None:
    if not _connections:
        return
    msg = json.dumps({"type": event_type, "data": data})
    dead: Set[WebSocket] = set()
    for ws in list(_connections):
        try:
            await ws.send_text(msg)
        except Exception:
            dead.add(ws)
    _connections.difference_update(dead)


async def _on_reading(address: int, value: float, timestamp: str) -> None:
    reg_meta = {r.address: r for r in _cfg.registers} if _cfg else {}
    meta = reg_meta.get(address)
    data = {
        "address": address,
        "value": value,
        "timestamp": timestamp,
        "name": meta.name if meta else str(address),
        "unit": meta.unit if meta else "",
        "low_limit": meta.low_limit if meta else 0.0,
        "high_limit": meta.high_limit if meta else 65535.0,
    }
    _current[address] = data
    await _broadcast("register_update", data)


async def _on_anomaly(anomaly: AnomalyEvent) -> None:
    reg_map = {r.address: r for r in _cfg.registers}
    reg = reg_map.get(anomaly.address)

    if reg:
        analyst = Analyst(_cfg)
        diagnosis, action = await analyst.diagnose(anomaly, reg)
    else:
        diagnosis = "Register not in config -- no diagnosis available."
        action = "Add register to config.yaml for full monitoring."

    evt = anomaly.to_dict()
    evt["diagnosis"] = diagnosis
    evt["recommended_action"] = action

    evt["id"] = await db.insert_anomaly(_cfg.database.path, evt)

    notifier = Notifier(_cfg)
    await notifier.notify(anomaly, diagnosis, action)

    await _broadcast("anomaly_event", evt)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    global _cfg
    _cfg = load_config()
    await db.init(_cfg.database.path)

    collector = Collector(_cfg, _on_reading, _on_anomaly)
    task = asyncio.create_task(collector.run())

    print(f"  Argus monitoring {len(_cfg.registers)} registers via {_cfg.modbridge.url}")
    print(f"  Ollama model: {_cfg.ollama.model}")

    yield

    collector.stop()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


def create_app() -> FastAPI:
    app = FastAPI(title="Argus", version="0.1.0", lifespan=_lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/status")
    async def status():
        return {
            "status": "running",
            "registers_monitored": len(_cfg.registers) if _cfg else 0,
            "modbridge_url": _cfg.modbridge.url if _cfg else None,
            "ollama_model": _cfg.ollama.model if _cfg else None,
        }

    @app.get("/registers")
    async def get_registers():
        reg_meta = {r.address: r for r in (_cfg.registers if _cfg else [])}
        result = []
        for addr, reading in _current.items():
            meta = reg_meta.get(addr)
            result.append({
                **reading,
                "name": meta.name if meta else str(addr),
                "unit": meta.unit if meta else "",
                "low_limit": meta.low_limit if meta else 0,
                "high_limit": meta.high_limit if meta else 65535,
            })
        return {"registers": result}

    @app.get("/registers/{address}")
    async def get_register(address: int):
        if address not in _current:
            raise HTTPException(status_code=404, detail=f"Register {address} not found")
        reading = _current[address]
        reg_meta = {r.address: r for r in (_cfg.registers if _cfg else [])}
        meta = reg_meta.get(address)
        return {
            **reading,
            "name": meta.name if meta else str(address),
            "unit": meta.unit if meta else "",
            "low_limit": meta.low_limit if meta else 0,
            "high_limit": meta.high_limit if meta else 65535,
        }

    @app.get("/registers/{address}/history")
    async def get_history(address: int, limit: int = 500):
        if not _cfg:
            raise HTTPException(status_code=503, detail="Not ready")
        readings = await db.get_readings(_cfg.database.path, address, limit)
        return {"address": address, "readings": readings}

    @app.get("/anomalies")
    async def get_anomalies(limit: int = 100):
        if not _cfg:
            raise HTTPException(status_code=503, detail="Not ready")
        anomalies = await db.get_anomalies(_cfg.database.path, limit)
        return {"anomalies": anomalies}

    @app.get("/anomalies/{anomaly_id}")
    async def get_anomaly(anomaly_id: int):
        if not _cfg:
            raise HTTPException(status_code=503, detail="Not ready")
        anomaly = await db.get_anomaly(_cfg.database.path, anomaly_id)
        if not anomaly:
            raise HTTPException(status_code=404, detail=f"Anomaly {anomaly_id} not found")
        return anomaly

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        await websocket.accept()
        _connections.add(websocket)
        # Send current state immediately on connect
        if _current:
            await websocket.send_text(
                json.dumps({"type": "snapshot", "data": list(_current.values())})
            )
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            _connections.discard(websocket)

    return app
