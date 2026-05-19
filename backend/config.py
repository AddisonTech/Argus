from __future__ import annotations
from typing import List
import yaml
from pydantic import BaseModel


class RegisterConf(BaseModel):
    address: int
    name: str
    unit: str = ""
    low_limit: float = 0.0
    high_limit: float = 65535.0


class ModBridgeConf(BaseModel):
    url: str = "http://localhost:3000"
    poll_interval: float = 5.0


class DetectionConf(BaseModel):
    window: int = 60
    sigma_threshold: float = 3.0
    cusum_threshold: float = 5.0
    roc_threshold: float = 0.20


class OllamaConf(BaseModel):
    url: str = "http://localhost:11434"
    model: str = "llama3.2"


class SmtpConf(BaseModel):
    host: str = ""
    port: int = 587
    username: str = ""
    password: str = ""
    from_addr: str = ""
    to: List[str] = []


class AlertConf(BaseModel):
    min_severity: str = "medium"
    teams_webhook: str = ""
    smtp: SmtpConf = SmtpConf()


class DatabaseConf(BaseModel):
    path: str = "./argus.db"


class ApiConf(BaseModel):
    port: int = 8000


class Config(BaseModel):
    modbridge: ModBridgeConf = ModBridgeConf()
    detection: DetectionConf = DetectionConf()
    ollama: OllamaConf = OllamaConf()
    alerts: AlertConf = AlertConf()
    database: DatabaseConf = DatabaseConf()
    api: ApiConf = ApiConf()
    registers: List[RegisterConf] = []


def load(path: str = "config.yaml") -> Config:
    try:
        with open(path) as f:
            data = yaml.safe_load(f) or {}
    except FileNotFoundError:
        print(f"  config: {path} not found, using defaults")
        data = {}
    return Config(**data)
