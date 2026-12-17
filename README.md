# Paala Pehredaar · पाला पहरेदार

**A frost-night guard for potato and mustard farmers.** At 5:30 PM a farmer gets a Hindi voice note: is tonight a frost night for *his* field? If he can't irrigate, a neighbour is asked to help. At 7 AM he's asked "पाला दिखा?" — and that answer teaches his village's frost threshold for the next night.

Built for **WeMakeDevs × AWS Winter Hacks** (17–20 Dec 2026), on AWS in `ap-south-1`.

> **The hard part:** deciding whether tonight is a frost night for one field when the forecast grid is kilometres wide and low-lying fields run colder — then learning each village's correction from the farmers' 7 AM answers.

## What it does

1. **5:30 PM IST.** A Hindi voice note and text on Telegram say whether tonight is a frost night for the farmer's field, when the forecast was issued, and that it is an estimate (अनुमान).
2. **His reply.** Two buttons: सिंचाई कर दी (irrigated) or नहीं कर सकता (can't). A spoken Hindi reply works too.
3. **Escalation.** On "can't", or after 45 minutes of silence, a neighbour or KVK volunteer is alerted. Cedar policies limit what they see to tonight's alert and the village.
4. **7 AM IST.** Every farmer is asked "पाला दिखा?". The answers move that village's frost threshold in 0.5 °C steps, clamped to ±3 °C.
5. **Replay.** A no-login page replays a real January 2023 Haryana frost night using the forecasts as issued then.

## Architecture

```mermaid
flowchart LR
  EB[EventBridge Scheduler<br/>17:30 and 07:00 IST] --> FO[Fan-out Lambda]
  FO --> SF[Step Functions<br/>one run per farmer]
  SF --> FC[Forecast Lambda<br/>Open-Meteo + S3 cache]
  FC --> RU[Rule Lambda<br/>deterministic frost rule]
  RU --> BR[Bedrock Nova Lite<br/>+ Guardrail + number check]
  BR --> PO[Polly hi-IN]
  PO --> TG[Telegram send<br/>waitForTaskToken]
  TG -->|button or voice reply| API[API Gateway webhook]
  API --> TR[Transcribe hi-IN]
  API -->|resume task| SF
  SF -->|can't or 45 min timeout| ES[Escalation Lambda<br/>Cedar policy]
  SF --> DB[(DynamoDB)]
  EB --> CAL[Morning calibration]
  CAL --> DB
```

## AWS services

| Service | Job | Without it |
|---|---|---|
| Step Functions (Standard) | One execution per farmer; `waitForTaskToken` with a 45-minute timeout and an escalation branch | A 45-minute human wait would need a server |
| EventBridge Scheduler | 17:30 and 07:00 runs in `Asia/Kolkata` | No nightly trigger |
| Lambda (Python 3.12, arm64) | Fetch, rule, wording, voice, webhook, escalation, calibration | No compute |
| Amazon Bedrock (Nova Lite) + Guardrail | Rewords the decided advice in simple Hindi; any number not in the facts sends the template instead | Plain template only |
| Amazon Polly (hi-IN) | Hindi voice note | Text only |
| Amazon Transcribe (hi-IN) | Spoken reply to intent | Buttons only |
| Cedar (AWS open source) | What a neighbour or volunteer may see | Escalation would leak data |
| DynamoDB | Farmers, villages, nights, task tokens | No memory or calibration |
| S3 | Forecast cache, voice notes | No cache or audio |
| API Gateway (HTTP API) | Telegram webhook and read API | No way in |
| CloudWatch, X-Ray, Powertools | Dashboard, alarms, traces, metrics | No proof it runs |
| AWS SAM CLI | All infrastructure in `infra/template.yaml` | Manual deploys |

Planned and tracked as issues (not claimed until built): Cognito volunteer console, Amazon Location map, Amplify Hosting, AWS Budgets alarm. See [docs/ISSUES.md](docs/ISSUES.md).

Cost per farmer per night is about ₹0.33 with a button reply ([docs/COST.md](docs/COST.md), estimated from published ap-south-1 rates).

## Build status

| Part | Status |
|---|---|
| SAM stack, DynamoDB, seed data, CI | Built (PRs #21, #22) |
| Frost-night state machine, scheduling | Built (PRs #23, #24) |
| Bedrock wording with Guardrail and fallback | Built (PR #25) |
| Cedar escalation policies | Built (PR #26) |
| Dashboard, alarms, cost doc | Built (PR #27) |
| Forecast, rule, calibration, Telegram, voice, replay | In progress, see issues #9 to #16 |
| Web app and volunteer console | In progress, see issues #17 to #20 |
| Live URL, demo video, field run | Added at submission |

Nothing in this table is claimed as working until it appears in the demo video.

## Honest limits

The forecast is a model grid, not a reading from the farmer's field; low-lying fields can be colder. The frost thresholds are rules of thumb that the village correction adjusts, and they are not validated. This is not an IMD advisory, and official IMD and KVK advice comes first. The replay uses forecasts as issued that night and we claim no prevented crop loss. The demo uses Telegram because SMS to Indian numbers needs DLT sender registration. A real field run would be a handful of farmers over a few nights, which shows the loop works and not that it reduces losses. Full list: [docs/LIMITS.md](docs/LIMITS.md).

## Run it yourself

```bash
make install          # dev dependencies
make test             # unit tests
make lint             # ruff, cfn-lint, offline SAM translation
make deploy PROFILE=paala   # sam build + deploy to ap-south-1
python scripts/seed.py      # load demo villages and farmers
python scripts/run_now.py   # start tonight's runs by hand
```

AWS account steps (Bedrock model access, Guardrail, secrets) are in [docs/AWS_SETUP.md](docs/AWS_SETUP.md).

## AI coding tools

Claude was used for planning, code and docs in this repo, and its commits carry a co-author trailer. All code was reviewed and run by the team.

## Docs
| Doc | What's in it |
|---|---|
| [docs/PLAN.md](docs/PLAN.md) | Scope, hour-by-hour plan, roles, definition of done |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Diagram, services and why, data model, frost rule, guardrails |
| [docs/AWS_SETUP.md](docs/AWS_SETUP.md) | Every AWS setup step, in order |
| [docs/SCORING.md](docs/SCORING.md) | Checklist to score top on every judging criterion |
| [docs/ISSUES.md](docs/ISSUES.md) | All 20 issues and owners |
| [docs/CONTRACTS.md](docs/CONTRACTS.md) | Input and output of every state machine step |
| [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | 2:50 video script and shot list |
| [docs/LIMITS.md](docs/LIMITS.md) | Honest limits, risks and fallbacks |
| [docs/COST.md](docs/COST.md) | Cost per farmer per night |
| [docs/WRITEUP.md](docs/WRITEUP.md) | Submission writeup draft |
| [docs/SUBMISSION.md](docs/SUBMISSION.md) | Final submission checklist |

## Repo layout
```
infra/        AWS SAM template, state machine definition
backend/      Lambda code (src/), prompts, Cedar policies, seed data, tests
frontend/     React + Vite web app on Amplify Hosting
scripts/      seed, run-now, smoke tests
docs/         plan and design docs
```

## Team
Aditya Kumar Singh ([@ADITYASINGH1206](https://github.com/ADITYASINGH1206)) · Sharad Polackal Sunil ([@sharadpolackalsunil](https://github.com/sharadpolackalsunil)) · Aditya Raj Gupta ([@AdityaRaj1304](https://github.com/AdityaRaj1304))

## Data credits
Weather data by [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0).
