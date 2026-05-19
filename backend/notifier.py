from __future__ import annotations
import asyncio
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx

from .config import Config
from .detector import AnomalyEvent

_SEVERITY_ORDER = ["low", "medium", "high", "critical"]

_SEVERITY_COLOR = {
    "low": "good",
    "medium": "warning",
    "high": "attention",
    "critical": "attention",
}


class Notifier:
    def __init__(self, cfg: Config) -> None:
        self._cfg = cfg

    def _should_notify(self, severity: str) -> bool:
        try:
            return (
                _SEVERITY_ORDER.index(severity)
                >= _SEVERITY_ORDER.index(self._cfg.alerts.min_severity)
            )
        except ValueError:
            return False

    async def notify(self, anomaly: AnomalyEvent, diagnosis: str, action: str) -> None:
        if not self._should_notify(anomaly.severity):
            return
        tasks = []
        if self._cfg.alerts.teams_webhook:
            tasks.append(self._teams(anomaly, diagnosis, action))
        smtp = self._cfg.alerts.smtp
        if smtp.host and smtp.to:
            tasks.append(asyncio.to_thread(self._email, anomaly, diagnosis, action))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _teams(self, anomaly: AnomalyEvent, diagnosis: str, action: str) -> None:
        payload = {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "themeColor": "FF4444" if anomaly.severity == "critical" else "FFA500",
            "summary": f"Argus: {anomaly.severity.upper()} on {anomaly.name}",
            "sections": [
                {
                    "activityTitle": f"**{anomaly.severity.upper()}** -- {anomaly.name}",
                    "activitySubtitle": f"Register {anomaly.address} | {anomaly.timestamp}",
                    "facts": [
                        {"name": "Value", "value": str(anomaly.value)},
                        {"name": "Detection", "value": anomaly.method},
                        {"name": "Diagnosis", "value": diagnosis},
                        {"name": "Action", "value": action},
                    ],
                }
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(self._cfg.alerts.teams_webhook, json=payload)
        except Exception as exc:
            print(f"  notifier: Teams failed -- {exc}")

    def _email(self, anomaly: AnomalyEvent, diagnosis: str, action: str) -> None:
        smtp = self._cfg.alerts.smtp
        msg = MIMEMultipart()
        msg["From"] = smtp.from_addr
        msg["To"] = ", ".join(smtp.to)
        msg["Subject"] = (
            f"[Argus] {anomaly.severity.upper()} -- "
            f"{anomaly.name} (register {anomaly.address})"
        )
        body = (
            f"Argus Anomaly Alert\n"
            f"{'=' * 40}\n"
            f"Register:  {anomaly.name} ({anomaly.address})\n"
            f"Severity:  {anomaly.severity.upper()}\n"
            f"Timestamp: {anomaly.timestamp}\n"
            f"Value:     {anomaly.value}\n"
            f"Detection: {anomaly.method}\n\n"
            f"Diagnosis:\n{diagnosis}\n\n"
            f"Recommended Action:\n{action}\n"
        )
        msg.attach(MIMEText(body, "plain"))
        try:
            with smtplib.SMTP(smtp.host, smtp.port) as server:
                server.starttls()
                server.login(smtp.username, smtp.password)
                server.sendmail(smtp.from_addr, smtp.to, msg.as_string())
        except Exception as exc:
            print(f"  notifier: email failed -- {exc}")
