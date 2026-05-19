from __future__ import annotations
import httpx

from .config import Config, RegisterConf
from .detector import AnomalyEvent

_PROMPT = """\
You are an industrial instrumentation and controls engineer reviewing a live process anomaly.

Register: {name} (address {address}){unit_line}
Configured operating range: {low_limit} to {high_limit}{unit_suffix}
Recent baseline ({window} readings): mean {mean:.2f}, stddev {stddev:.2f}
Detection methods triggered: {methods}
Sigma score: {sigma:.2f}
CUSUM score: {cusum:.2f}
Rate of change: {roc:.4f} (fraction of operating range per interval)

Write two things:

1. DIAGNOSIS: A 2-4 sentence explanation of what this anomaly likely indicates physically. \
Reference the specific values. Be concrete about likely root causes given the register name and type.

2. RECOMMENDED ACTION: One sentence describing the most important immediate action.

Respond in exactly this format with no other text:
DIAGNOSIS: <text>
RECOMMENDED ACTION: <text>
"""


class Analyst:
    def __init__(self, cfg: Config) -> None:
        self._cfg = cfg

    async def diagnose(self, anomaly: AnomalyEvent, reg: RegisterConf) -> tuple[str, str]:
        unit_line = f"\nUnit: {reg.unit}" if reg.unit else ""
        unit_suffix = f" {reg.unit}" if reg.unit else ""

        prompt = _PROMPT.format(
            name=anomaly.name,
            address=anomaly.address,
            unit_line=unit_line,
            unit_suffix=unit_suffix,
            low_limit=reg.low_limit,
            high_limit=reg.high_limit,
            window=self._cfg.detection.window,
            mean=anomaly.baseline_mean,
            stddev=anomaly.baseline_stddev,
            methods=anomaly.method,
            sigma=anomaly.sigma_score,
            cusum=anomaly.cusum_score,
            roc=anomaly.roc_value,
        )

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    f"{self._cfg.ollama.url}/api/generate",
                    json={"model": self._cfg.ollama.model, "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                text: str = resp.json().get("response", "").strip()
        except Exception as exc:
            print(f"  analyst: Ollama request failed -- {exc}")
            return (
                f"Diagnosis unavailable (Ollama unreachable: {exc})",
                "Verify Ollama is running and the configured model is pulled.",
            )

        diagnosis = ""
        action = ""
        for line in text.splitlines():
            if line.startswith("DIAGNOSIS:"):
                diagnosis = line[len("DIAGNOSIS:"):].strip()
            elif line.startswith("RECOMMENDED ACTION:"):
                action = line[len("RECOMMENDED ACTION:"):].strip()

        if not diagnosis:
            diagnosis = text
        if not action:
            action = "Review register history and inspect associated equipment."

        return diagnosis, action
