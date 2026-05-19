# Argus

> Live Modbus register monitoring with statistical anomaly detection, plain-English diagnosis, and real-time alerting -- 100% local, no cloud dependency.

Argus sits on top of [ModBridge](https://github.com/AddisonTech/ModBridge) and watches your field data continuously. When a register drifts, spikes, or trends outside its normal operating envelope, Argus flags it, generates a diagnosis, and fires an alert before the problem becomes a failure.

---

## How it works

```
ModBridge REST API
       |
       v
  [ Collector ]  polls live register values on a configurable interval
       |
       v
  [ Detector ]   runs three statistical checks per register:
                   - 3-sigma control limits  (out-of-range)
                   - CUSUM                   (slow drift)
                   - Rate-of-change          (sudden spikes)
       |
    anomaly?
       |
       v
  [ Analyst ]    queries a local Ollama model with the anomaly context
                 and returns a plain-English diagnosis + recommended action
       |
       v
  [ Notifier ]   fires a Teams webhook or SMTP email at configurable
                 severity thresholds
       |
       v
  [ Dashboard ]  React frontend -- live trend charts, anomaly timeline,
                 diagnosis cards, severity indicators
```

Everything runs locally via Docker Compose. One command starts the full stack.

---

## Quickstart

**Prerequisites:** Docker, Docker Compose, [ModBridge](https://github.com/AddisonTech/ModBridge) (or ModBridge_py), [Ollama](https://ollama.com) with at least one model pulled.

```sh
git clone https://github.com/AddisonTech/Argus
cd Argus
cp config.example.yaml config.yaml
# edit config.yaml -- set your ModBridge URL and Ollama model
docker compose up
```

Dashboard opens at `http://localhost:5173`. API at `http://localhost:8000`.

**No real hardware?** Start the ModBridge simulator first:

```sh
# Terminal 1
modbridge simulate --config examples/factory_floor.toml

# Terminal 2
modbridge serve --host localhost --registers 40001-40020 --port 3000

# Terminal 3
docker compose up
```

---

## Configuration

All config lives in `config.yaml`. Copy `config.example.yaml` to get started.

```yaml
modbridge:
  url: "http://localhost:3000"
  poll_interval: 5            # seconds between register reads

detection:
  window: 60                  # number of readings used to build the baseline
  sigma_threshold: 3.0        # standard deviations before a control limit alert
  cusum_threshold: 5.0        # CUSUM score before a drift alert
  roc_threshold: 0.20         # fraction of operating range change per interval

ollama:
  url: "http://localhost:11434"
  model: "llama3.2"           # any model you have pulled locally

alerts:
  min_severity: "medium"      # low | medium | high | critical
  teams_webhook: ""           # leave blank to disable
  smtp:
    host: ""
    port: 587
    username: ""
    password: ""
    from: ""
    to: []

database:
  path: "./argus.db"          # SQLite -- created automatically on first run

api:
  port: 8000

registers:
  - address: 40001
    name: "Supply Temperature"
    unit: "F"
    low_limit: 60
    high_limit: 200
  - address: 40002
    name: "Discharge Pressure"
    unit: "PSI"
    low_limit: 0
    high_limit: 150
  - address: 40003
    name: "Motor Current"
    unit: "A"
    low_limit: 0
    high_limit: 50
```

Any register in the `registers` list will be tracked individually. Registers not listed are still collected but treated as unmonitored (no anomaly detection, no alerts).

---

## Detection methods

Argus runs three independent checks on every register. An anomaly event is created when any check trips.

### 3-sigma control limits

Builds a rolling mean and standard deviation from the last `window` readings. Flags any value that falls outside `mean ± (sigma_threshold * stddev)`. Effective for catching step changes and sustained out-of-range conditions.

### CUSUM (Cumulative Sum)

Tracks cumulative deviation from the baseline mean. Catches slow upward or downward drift that stays within control limits but is consistently trending in one direction -- the kind of change that precedes equipment wear or fouling. Resets when the score crosses zero.

### Rate-of-change

Flags readings where the change from the previous value exceeds `roc_threshold` expressed as a fraction of the register's defined operating range (`high_limit - low_limit`). Catches sudden spikes or drops that control limits may not catch if the spike is brief.

---

## Anomaly severity

Each anomaly is assigned a severity level used for alert thresholds and dashboard color coding.

| Severity | Trigger |
|---|---|
| `low` | Single method tripped, value near the boundary |
| `medium` | Single method tripped clearly, or two methods tripped simultaneously |
| `high` | All three methods tripped, or CUSUM sustained for 5+ consecutive readings |
| `critical` | Value outside hard limits (`low_limit` / `high_limit`) defined in config |

---

## API

The FastAPI backend exposes the following endpoints.

```
GET  /status                     system health and last poll timestamp
GET  /registers                  current values for all monitored registers
GET  /registers/{address}        current value and anomaly state for one register
GET  /registers/{address}/history  recent readings (default last 500)
GET  /anomalies                  recent anomaly events (default last 100)
GET  /anomalies/{id}             single anomaly event including diagnosis
WS   /ws                         WebSocket -- streams register updates and anomaly events live
```

**Example anomaly event:**

```json
{
  "id": 42,
  "timestamp": "2026-05-19T08:14:33Z",
  "address": 40003,
  "name": "Motor Current",
  "method": "cusum",
  "severity": "high",
  "value": 47.2,
  "baseline_mean": 31.4,
  "baseline_stddev": 2.1,
  "cusum_score": 8.3,
  "diagnosis": "Motor current has been climbing steadily over the last 14 readings, now 7.4 standard deviations above the established baseline. Gradual current rise on a fixed-speed motor typically indicates increasing mechanical load -- check for bearing wear, coupling misalignment, or product buildup on the driven equipment. Recommend inspection before next scheduled maintenance window.",
  "recommended_action": "Inspect motor coupling and driven load. Pull vibration readings if available. Monitor for continued rise."
}
```

---

## Dashboard

The React dashboard provides a live view of all monitored registers.

**Register panel** -- current value, trend sparkline, anomaly state badge, time since last anomaly.

**Trend chart** -- full time-series view for a selected register with control limit bands overlaid. Anomaly events shown as markers on the chart. Configurable time window (15m / 1h / 6h / 24h).

**Anomaly feed** -- chronological list of recent anomaly events. Click any event to expand the full diagnosis card.

**System status** -- ModBridge connection state, last poll timestamp, Ollama model status, alert delivery status.

---

## Alerts

### Teams

Set `teams_webhook` in `config.yaml` to an Incoming Webhook URL. Argus posts a formatted card with the register name, severity, current value, and a one-line summary of the diagnosis.

### Email (SMTP)

Fill in the `smtp` block. Works with any SMTP server including Gmail (app password), Office 365, or a local relay. Sends a plain-text email with the full diagnosis and recommended action.

Alerts fire once per anomaly event. Argus does not re-alert for the same sustained condition until the register returns to normal and trips again.

---

## ModBridge simulator config

The `examples/` directory includes a ready-to-use ModBridge simulator config that generates realistic anomalies for demo purposes.

```sh
modbridge simulate --config examples/factory_floor.toml
```

The config defines a small factory floor scenario: four registers (supply temperature, discharge pressure, motor current, tank level) with mixed behaviors. Motor current uses a slow counter to simulate gradual load increase, triggering a CUSUM alert after approximately 90 seconds.

---

## Project structure

```
Argus/
  backend/
    collector.py     # polls ModBridge REST API, persists readings to SQLite
    detector.py      # 3-sigma, CUSUM, and rate-of-change detection
    analyst.py       # Ollama integration -- generates diagnosis and action
    notifier.py      # Teams webhook and SMTP alerting
    api.py           # FastAPI REST API and WebSocket
    db.py            # SQLite schema and query functions
    config.py        # YAML config loader and validation
  frontend/
    src/
      components/
        Dashboard.tsx
        TrendChart.tsx
        AnomalyCard.tsx
        RegisterPanel.tsx
        StatusBar.tsx
      App.tsx
      main.tsx
    package.json
    vite.config.ts
  examples/
    factory_floor.toml    # ModBridge simulator config for demo
    config.example.yaml   # annotated config template
  docker-compose.yml
  Dockerfile.backend
  Dockerfile.frontend
  README.md
```

---

## Related

- [ModBridge](https://github.com/AddisonTech/ModBridge) -- Rust Modbus TCP utility (data source)
- [ModBridge_py](https://github.com/AddisonTech/ModBridge_py) -- Python equivalent

---

## License

MIT -- see [LICENSE](LICENSE)
