# Step contracts

The frost-night state machine (`infra/statemachine/frost_night.asl.json`) calls one Lambda per step. Each step owns its input and output shape below. Keep the shapes when replacing a placeholder; the state machine and the other steps depend on them.

```
LoadFarmer → FetchForecast → DecideRisk ─NONE→ RecordNight
                                  └─WATCH/FROST→ WordMessage → SpeakMessage → SendAndWait
SendAndWait ─irrigated→ RecordNight
            ─cant / timeout→ Escalate → RecordNight
any step failing after retries → RecordFailure → Failed
```

| Step | Handler | Owner / issue | Status |
|---|---|---|---|
| LoadFarmer | `night.app.load` | Aditya K S · #3 | real |
| FetchForecast | `fetch.app.handler` | Sharad · #9 | placeholder |
| DecideRisk | `rule.app.handler` | Sharad · #10 | placeholder (temperature only) |
| WordMessage | `word.app.handler` | Aditya K S · #5 | templates; Bedrock in #5 |
| SpeakMessage | `speak.app.handler` | Sharad · #13 | placeholder (no audio) |
| SendAndWait | `telegram.send.handler` | Sharad · #12 | stores token; Telegram send in #12 |
| Escalate | `escalate.app.handler` | Sharad · #15 | placeholder (no message sent) |
| RecordNight / RecordFailure | `night.app.finish` | Aditya K S · #3 | real |

## Execution input
```json
{"farmerId": "demo-balwinder", "date": "2026-12-18", "replyTimeoutSeconds": 120}
```
`replyTimeoutSeconds` is optional (default from the `ReplyTimeoutSeconds` stack parameter, 2700 s). Use 60–120 s when rehearsing the demo.

## LoadFarmer
- out: `{farmer, village, replyTimeoutSeconds}` → stored at `$.ctx`

## FetchForecast
- in: `{farmer: {lat, lon, ...}, date}`
- out (stored at `$.fetched.forecast`):
```json
{
  "source": "open-meteo",
  "issuedAt": "2026-12-18T14:00:00+05:30",
  "gridLat": 29.15, "gridLon": 75.75, "gridDistanceKm": 3.2,
  "hourly": {
    "time": ["2026-12-18T22:00", "..."],
    "temperature_2m": [], "dew_point_2m": [], "cloud_cover": [],
    "wind_speed_10m": [], "soil_temperature_0cm": []
  }
}
```
Hours cover the night (22:00 to 06:00 IST).

## DecideRisk
- in: `{forecast, village: {offsetC, ...}, farmer, date}`
- out (stored at `$.decision`):
```json
{
  "risk": "FROST",
  "hoursAtRisk": ["02:00", "03:00", "04:00", "05:00", "06:00"],
  "reason": "adjusted minimum 0.3 C, clear sky, calm wind",
  "facts": {
    "minTempC": 0.8, "adjMinTempC": 0.3, "offsetC": -0.5,
    "cloudMeanPct": 5, "windMeanMs": 1.0, "soilMinC": -0.2,
    "startHour": "02:00", "endHour": "06:00",
    "forecastIssuedAt": "2026-12-18T14:00:00+05:30", "gridDistanceKm": 3.2
  }
}
```
**Rule:** every number the farmer reads must come from `facts`. The Bedrock number check (#5) enforces it.

## WordMessage
- out: `{text (Hindi), textEn, usedTemplate}`

## SpeakMessage
- out: `{audioKey: "audio/<farmerId>/<date>.ogg" | null}`. Null means text only.

## SendAndWait (`.waitForTaskToken`)
- in: `{taskToken, kind: "evening", farmer, date, decision, message, audio}`
- The handler stores the token with `Store.save_token(...)` and returns. The execution then waits.
- To resume, whoever receives the reply calls `Store.claim_token(tokenId)` (single use), then:
```python
sfn.send_task_success(taskToken=t["taskToken"], output=json.dumps({"answer": "irrigated" | "cant", "via": "button" | "voice" | "text"}))
```
- On timeout, the state machine sets `$.reply = {"answer": "timeout"}` and escalates.

## Escalate
- in: `{farmer, village, date, decision, reply}`
- out: `{escalated, to, reason}`. `to` is a farmerId or `kvk:<villageId>`.

## RecordNight
Writes one `nights` row (see `night.app.night_record`) and emits the CloudWatch metrics `NightsRecorded`, `AlertsSent`, `Replies`, `Escalations` and `NightsFailed`.

## Rehearsing without Telegram
```bash
aws stepfunctions start-execution --state-machine-arn <StateMachineArn> \
  --input '{"farmerId":"demo-balwinder","date":"2026-12-18","replyTimeoutSeconds":120}'
python scripts/resume.py --farmer demo-balwinder --date 2026-12-18 --answer cant
```

## Schedules
| Schedule | Time (Asia/Kolkata) | Target input | Night date used |
|---|---|---|---|
| `paala-<stage>-evening` | 17:30 daily | `{"kind": "evening"}` | today |
| `paala-<stage>-morning` | 07:00 daily | `{"kind": "morning"}` | yesterday (the night just passed) |

Both call `schedule.fanout.handler`, which starts one execution per active farmer (named `<farmerId>-<date>-evening`, so repeats never double up) or invokes `calibrate.morning.handler` (#11) per farmer.

Schedules are **off in `dev`** (`ScheduleState=DISABLED`) and **on in `demo`**. Run by hand any time:
```bash
python scripts/run_now.py --kind evening --farmer demo-balwinder --timeout 120 --profile paala
python scripts/run_now.py --kind morning --date 2026-12-18 --profile paala
```
