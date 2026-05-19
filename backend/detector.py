from __future__ import annotations
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from .config import Config, RegisterConf

SEVERITY_ORDER = ["low", "medium", "high", "critical"]


@dataclass
class AnomalyEvent:
    timestamp: str
    address: int
    name: str
    method: str
    severity: str
    value: float
    baseline_mean: float = 0.0
    baseline_stddev: float = 0.0
    sigma_score: float = 0.0
    cusum_score: float = 0.0
    roc_value: float = 0.0
    diagnosis: str = ""
    recommended_action: str = ""

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


class Detector:
    def __init__(self, cfg: Config) -> None:
        self._cfg = cfg
        self._reg_map: Dict[int, RegisterConf] = {r.address: r for r in cfg.registers}
        self._cusum: Dict[int, Tuple[float, float]] = {}
        self._prev: Dict[int, float] = {}

    def check(self, address: int, value: float, history: List[float]) -> Optional[AnomalyEvent]:
        reg = self._reg_map.get(address)
        if reg is None or len(history) < 3:
            return None

        dcfg = self._cfg.detection
        window = min(len(history), dcfg.window)
        recent = history[-window:]

        mean = sum(recent) / len(recent)
        variance = sum((x - mean) ** 2 for x in recent) / max(len(recent) - 1, 1)
        stddev = math.sqrt(variance) if variance > 0 else 1.0

        methods: List[str] = []

        # Hard limits
        if value < reg.low_limit or value > reg.high_limit:
            methods.append("hard_limit")

        # 3-sigma control limit
        sigma_score = abs(value - mean) / stddev
        if sigma_score > dcfg.sigma_threshold:
            methods.append("control_limit")

        # CUSUM (adaptive: threshold is cusum_threshold * stddev)
        k = 0.5 * stddev
        cp, cn = self._cusum.get(address, (0.0, 0.0))
        cp = max(0.0, cp + (value - mean - k))
        cn = max(0.0, cn + (mean - k - value))
        self._cusum[address] = (cp, cn)
        cusum_score = max(cp, cn)
        if cusum_score > dcfg.cusum_threshold * stddev:
            methods.append("cusum")

        # Rate of change
        prev = self._prev.get(address)
        self._prev[address] = value
        roc_value = 0.0
        if prev is not None:
            span = max(reg.high_limit - reg.low_limit, 1.0)
            roc_value = abs(value - prev) / span
            if roc_value > dcfg.roc_threshold:
                methods.append("rate_of_change")

        if not methods:
            return None

        severity = self._severity(methods, sigma_score)

        return AnomalyEvent(
            timestamp=datetime.now(timezone.utc).isoformat(),
            address=address,
            name=reg.name,
            method=", ".join(methods),
            severity=severity,
            value=value,
            baseline_mean=round(mean, 4),
            baseline_stddev=round(stddev, 4),
            sigma_score=round(sigma_score, 3),
            cusum_score=round(cusum_score, 3),
            roc_value=round(roc_value, 4),
        )

    def reset_cusum(self, address: int) -> None:
        self._cusum[address] = (0.0, 0.0)

    @staticmethod
    def _severity(methods: List[str], sigma_score: float) -> str:
        if "hard_limit" in methods:
            return "critical"
        n = len(methods)
        if n >= 3 or (n == 2 and "cusum" in methods):
            return "high"
        if n == 2:
            return "medium"
        if sigma_score > 4.5:
            return "medium"
        return "low"
