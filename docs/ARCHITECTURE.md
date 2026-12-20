# Architecture

One Step Functions execution per farmer carries the whole night, from the 5:30 PM trigger to escalation. The frost rule is plain code; Bedrock only words its decision. Region: `ap-south-1` (Mumbai).

```mermaid
flowchart LR
  SCH["EventBridge Scheduler<br/>17:30 + 07:00 IST"] --> FAN["Lambda fan-out<br/>one run per farmer"]
  FAN --> SFN
  subgraph SFN["Step Functions (Standard) — frost night"]
    F["Fetch forecast<br/>Lambda + S3 cache"] --> R["Frost rule<br/>Lambda, code decides"]
    R -->|FROST / WATCH| W["Word it<br/>Bedrock Nova Lite + Guardrail<br/>number check, template fallback"]
    R -->|NONE| L["Log night"]
    W --> P["Speak it<br/>Polly hi-IN"]
    P --> T["Send + wait<br/>task token, 45 min"]
    T -->|irrigated| L
    T -->|can't / timeout| E["Escalate<br/>Cedar check → neighbour / KVK"]
    E --> L
  end
  T <-->|voice note, buttons| TG["Telegram"]
  TG --> API["API Gateway HTTP API<br/>webhook"]
  API --> WH["Lambda webhook<br/>buttons; Transcribe hi-IN for voice replies is built but blocked in our account"]
  WH -->|SendTaskSuccess| T
  WH --> DDB[("DynamoDB<br/>farmers · nights · replies · villages")]
  L --> DDB
  MORN["07:00 check<br/>पाला दिखा?"] --> CAL["Calibration Lambda<br/>village offset"] --> DDB
  WEB["React app<br/>Amplify Hosting"] --> API
  WEB --> LOC["Amazon Location<br/>maps + place search"]
  VOL["KVK volunteer"] --> COG["Cognito"] --> WEB
  OM["Open-Meteo<br/>forecast + historical forecast"] -.-> F
  S3[("S3<br/>voice notes · forecast cache · replay")] --- F
  S3 --- P
```

## Services and why each one is there

| Service | Job | Without it |
|---|---|---|
| EventBridge Scheduler | 17:30 risk run and 07:00 frost check, in `Asia/Kolkata` | No nightly trigger |
| Step Functions (Standard) | One execution per farmer; `waitForTaskToken` with a 45-minute heartbeat; escalation branch | A 45-minute human wait would need a server |
| Lambda (Python 3.12, arm64) | Fetch, rule, calibration, fan-out, webhook, escalation | No compute |
| Amazon Bedrock (Nova Lite) + Guardrail | Rewords the decided advice in simple Hindi; any number not in the facts → template text | Plain template only |
| Amazon Polly (`hi-IN`, Kajal neural) | Hindi voice note for farmers who don't read | Text only |
| Amazon Transcribe (`hi-IN`) | Farmer's voice reply → intent. Built, but an organisation policy blocks it in our account, so it is not demonstrated | Buttons only (the path we use) |
| Cedar (AWS open source) | Who may see what: a neighbour sees tonight's alert and the village, never history or exact location | Escalation leaks data |
| Amazon Cognito | Sign-in for KVK volunteers' console | No safe volunteer access |
| API Gateway (HTTP API) | Telegram webhook (secret header checked) and read API for the web app | No way in |
| DynamoDB (on-demand) | Farmers, nightly decisions, replies, village offsets, task tokens | No memory or calibration |
| Amazon S3 | Voice notes (presigned links), forecast cache, frozen replay data | No replay, no audio |
| Amplify Hosting | Web app | Judges can't try it |
| Amazon Location Service | Map tiles and village search | Farmers type coordinates |
| CloudWatch + X-Ray (via Powertools) | Dashboard: alerts sent, replies, escalations, rule latency; alarms on errors | No proof it runs |
| AWS Budgets | Spend alarm at $20 | Credits could vanish |
| AWS SAM CLI (open source) | All infrastructure in `infra/template.yaml`, one `sam deploy` | Manual deploys |
| Powertools for AWS Lambda (open source) | Logging, tracing, metrics, idempotency on webhook | Weak observability |
| Strands Agents (open source, stretch) | "Ask Pehredaar" agent over read-only tools | Fixed messages only |

## Data model (DynamoDB, single-table optional; four tables for clarity)

| Table | PK | SK | Fields |
|---|---|---|---|
| `Farmers` | `farmerId` | — | name, telegramChatId, lang, lat, lon (rounded 0.01°), villageId, crops, neighbourId, consentEscalation |
| `Villages` | `villageId` | — | name, district, lat, lon, offsetC, nObservations, lastUpdated |
| `Nights` | `farmerId` | `date` | forecastIssuedAt, gridDistanceKm, minTempC, dewPointC, cloud, wind, soilTempC, risk, reason, messageText, audioKey, reply, replyAt, escalated, escalatedTo, frostSeen |
| `Tokens` | `tokenId` (short, fits Telegram callback_data) | — | taskToken, farmerId, date, kind, used, expiresAt (TTL) |

## Frost rule (first draft — tune on Thu)

Deterministic, unit-tested, explained in every message.

```
adjMin   = forecastMinTemp(00–07 IST) + village.offsetC
clearSky = cloud_cover(night mean) <= 30 %
calm     = wind_speed_10m(night mean) <= 2 m/s
groundCold = soil_temperature_0cm(min) <= 2 °C

FROST  if adjMin <= 2 °C and clearSky and calm
       or groundCold and clearSky
WATCH  if adjMin <= 4 °C and (clearSky or calm)
NONE   otherwise
```

Calibration (07:00 answers, per village): if most farmers report frost on a night we called NONE/WATCH → `offsetC -= 0.5`; if most report no frost on a FROST night → `offsetC += 0.5`; clamp to ±3 °C; record every change with its evidence.

## Guardrails ("code decides, AI only words")
- The rule's output is final; Bedrock may only reword it.
- Every number in Bedrock's text must appear in the facts object, otherwise the template text is sent.
- Bedrock Guardrail blocks off-topic and harmful content; prompts are versioned in `backend/prompts/`.
- Every message carries the forecast issue time and "अनुमान" (estimate).

## Security & privacy
- Least-privilege IAM role per Lambda (SAM policy templates).
- Webhook checks `X-Telegram-Bot-Api-Secret-Token`.
- Secrets in SSM Parameter Store SecureString.
- Farm coordinates rounded to ~1 km for anything shown to others; Cedar decides escalation visibility.
- Voice notes in a private bucket, shared by short-lived presigned URL.
