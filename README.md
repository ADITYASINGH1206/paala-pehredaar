# Paala Pehredaar · पाला पहरेदार

[![AWS](https://img.shields.io/badge/AWS-ap--southeast--2-FF9900?logo=amazonwebservices&logoColor=white)](https://main.dxcgs0xh6jl9c.amplifyapp.com/app/aws)
[![Step Functions](https://img.shields.io/badge/AWS-Step%20Functions-FF4F8B)](https://main.dxcgs0xh6jl9c.amplifyapp.com/app/judge)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](backend/src)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**A frost-night guard for potato and mustard farmers.** At 5:30 PM a farmer gets a Hindi voice note: is tonight a frost night for *his* field? If he can't irrigate, a neighbour is asked to help. At 7 AM he's asked "पाला दिखा?", and that answer teaches his village's frost threshold for the next night.

Built for **WeMakeDevs × AWS Winter Hacks** (17–20 Dec 2026). Runs on AWS in `ap-southeast-2` (Sydney).

[![Watch the 3-minute demo](https://img.youtube.com/vi/6VoAYXVVOAU/maxresdefault.jpg)](https://youtu.be/6VoAYXVVOAU)

**[▶ Demo video (2:57)](https://youtu.be/6VoAYXVVOAU)** · **[Live web app](https://main.dxcgs0xh6jl9c.amplifyapp.com)** · **[Judge mode](https://main.dxcgs0xh6jl9c.amplifyapp.com/app/judge)** · **[Writeup](docs/WRITEUP.md)** · [MIT license](LICENSE)

![AWS](https://img.shields.io/badge/AWS-ap--southeast--2-FF9900) ![Step Functions](https://img.shields.io/badge/Step%20Functions-waitForTaskToken-8C4FFF) ![Python](https://img.shields.io/badge/Python-3.12-3776AB) ![License](https://img.shields.io/badge/license-MIT-green)

**Contents:** [Live](#live) · [Try it](#try-it-in-two-minutes) · [How it is built](#how-it-is-built) · [What it does](#what-it-does) · [Architecture](#architecture) · [AWS services](#aws-services) · [Build status](#build-status) · [Telegram bot](#telegram-bot) · [Judge mode](#judge-mode) · [Honest limits](#honest-limits) · [Run it yourself](#run-it-yourself) · [Docs](#docs) · [Team](#team)

![Paala Pehredaar homepage](docs/img/landing-hero.png)

> **The hard part:** deciding whether tonight is a frost night for one field when the forecast grid is kilometres wide and low-lying fields run colder, then learning each village's correction from the farmers' 7 AM answers.

## Live

| | Link |
|---|---|
| Web app (Amplify Hosting, no login) | [main.dxcgs0xh6jl9c.amplifyapp.com](https://main.dxcgs0xh6jl9c.amplifyapp.com) · [Judge mode](https://main.dxcgs0xh6jl9c.amplifyapp.com/app/judge) · [Jan 2023 Replay](https://main.dxcgs0xh6jl9c.amplifyapp.com/app/replay) |
| Backend API (deployed on AWS `demo`) | [`/health`](https://et8hyao87k.execute-api.ap-southeast-2.amazonaws.com/demo/health) · [`/villages`](https://et8hyao87k.execute-api.ap-southeast-2.amazonaws.com/demo/villages) · [`/replay/2023-01-16`](https://et8hyao87k.execute-api.ap-southeast-2.amazonaws.com/demo/replay/2023-01-16) |
| Telegram bot | Open the bot and send `/start` (Hindi or English) |
| Demo video (2:57, YouTube) | [youtu.be/6VoAYXVVOAU](https://youtu.be/6VoAYXVVOAU) |

The API links above are public and need no login. The web app is the same repo's `frontend/` on Amplify Hosting.

## Try it in two minutes

1. Open the web app and scroll the homepage through one night (17:30 to 07:00).
2. Go to **Judge mode** and press start. A real Step Functions run begins on AWS; each step is stamped with what AWS returned (forecast, decision, wording, Polly audio, Cedar check, DynamoDB record).
3. Tap **नहीं कर सकता** when the run waits for a reply, and watch the escalation and the Cedar decision.
4. Open **Jan 2023 Replay** for a real Haryana frost night, no login.

## How it is built

- **Code decides, AI only words.** The frost rule is plain code. Bedrock may reword the decided advice in simple Hindi, and any number that is not in the facts sends the template instead.
- **A person is a step in the workflow.** One Step Functions execution per farmer per night waits up to 45 minutes for his reply, then escalates.
- **Least privilege for helpers.** Cedar policies limit what a neighbour or volunteer sees to tonight's alert and the village.
- **Everything is declared.** All infrastructure is in `infra/template.yaml`; `bash scripts/deploy.sh` does the rest.

![One night, scrolled: 19:07 and 06:36](docs/img/scroll-night.png)

*The scroll scene is an illustration with example numbers. Real numbers come from the forecast and the replay.*

## What it does

1. **5:30 PM IST.** A Hindi voice note and text on Telegram say whether tonight is a frost night for the farmer's field, when the forecast was issued, and that it is an estimate (अनुमान).
2. **His reply.** Two buttons: सिंचाई कर दी (irrigated) or नहीं कर सकता (can't). A spoken Hindi reply is built too, but see the limits table: our AWS account's organisation policy blocks Transcribe, so buttons are the tested path.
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
| Amazon Cognito | KVK volunteer sign-in; JWT authorizer on `/escalations` | No safe volunteer access |
| Amazon Location | Village map, search, read-only browser key | Farmers type coordinates |
| API Gateway (HTTP API) | Telegram webhook and read API | No way in |
| CloudWatch, X-Ray, Powertools | Dashboard, alarms, traces, metrics | No proof it runs |
| AWS SAM CLI | All infrastructure in `infra/template.yaml` | Manual deploys |

Also in the template: Amazon Cognito (KVK volunteer sign-in, JWT authorizer on the API), Amazon Location (map, village search, browser key). Amplify Hosting and AWS Budgets are set up in the console ([docs/DEPLOY_ACCESS.md](docs/DEPLOY_ACCESS.md)).

Cost per farmer per night is about ₹0.33 with a button reply ([docs/COST.md](docs/COST.md), estimated from published Mumbai rates; Sydney prices differ slightly).

## Build status

| Part | Status |
|---|---|
| SAM stack, DynamoDB, seed data, CI | Built, deployed (ap-southeast-2) |
| Frost-night state machine, 17:30 / 07:00 schedules | Built, deployed |
| Forecast fetch, frost rule, Bedrock wording, Polly voice | Built, deployed |
| Telegram bot: sign-up, commands, Hindi / English, buttons, Polly voice note, escalation with Cedar, morning check | Built, deployed, tested on Telegram |
| Spoken Hindi replies (Transcribe hi-IN) | Code built; **blocked in our AWS account by an organisation policy, so not demonstrated**. Buttons are the reply path |
| Bot commands (`/aaj`, `/invite`, `/lang`, `/madad`, `/stop`), Hindi / English choice, button onboarding, neighbour "I'll help" | Built, deployed (ap-southeast-2) |
| Judge mode: one real run on the deployed stack from the browser | Built, deployed (ap-southeast-2) |
| Web app: homepage with scroll-through-the-night, tonight map, farmer phone, replay, KVK console, AWS page | Built, deployed ([Amplify](https://main.dxcgs0xh6jl9c.amplifyapp.com)) |
| Read API (`/villages`, `/escalations`), Cognito, Amazon Location | Built, deployed |
| Demo video | [Published on YouTube](https://youtu.be/6VoAYXVVOAU) |
| Field run with real farmers | Not done. Tested by the team on two real phones, as shown in the video |

Nothing in this table is claimed as working until it appears in the demo video.

## Telegram bot

| Farmer does | Bot does |
|---|---|
| `/start` | Sign-up: name, village (buttons), crops, neighbour, consent (buttons). Language buttons appear first; `/lang` switches later |
| Nothing, 17:30 | Hindi voice note + text with **सिंचाई कर दी** / **नहीं कर सकता** buttons |
| Taps a button or types | Resumes the waiting Step Functions run. A voice reply falls back to the buttons here, because Transcribe is blocked in our account |
| Silent 45 min, or "can't" | Alerts the neighbour with a **मैं मदद करूँगा 🤝** button; tells the farmer who is coming |
| Nothing, 07:00 | "पाला दिखा?" with हाँ / नहीं; the answer moves the village offset |
| `/aaj` | Tonight's risk for his village right now (recorded decision, or a fresh check) |
| `/invite` | A link; whoever joins through it becomes his helper |
| `/lang` | Switch between हिन्दी and English: every message, button and alert follows it. Voice notes and spoken replies stay Hindi, so English farmers get text and buttons |
| `/madad`, `/stop` | Help text; stop evening alerts |

## Judge mode

`/app/judge` starts a real execution of the frost-night state machine on the deployed stack for a judge-only farmer. It shows each step as AWS returns it: forecast, rule decision, Bedrock wording, the Polly audio file, the wait, the Cedar-checked escalation, and the DynamoDB record. The judge farmer has no Telegram chat and a fixed cold night, so no real farmer is messaged, and it is inactive, so the nightly schedule never runs it. One run at a time; the wait times out after 60 seconds.

## Honest limits

The forecast is a model grid, not a reading from the farmer's field; low-lying fields can be colder. The frost thresholds are rules of thumb that the village correction adjusts, and they are not validated. This is not an IMD advisory, and official IMD and KVK advice comes first. The replay uses forecasts as issued that night and we claim no prevented crop loss. The demo uses Telegram because SMS to Indian numbers needs DLT sender registration. A real field run would be a handful of farmers over a few nights, which shows the loop works and not that it reduces losses. Full list: [docs/LIMITS.md](docs/LIMITS.md).

## Run it yourself

```bash
make install          # dev dependencies
make test             # unit tests
make lint             # ruff, cfn-lint, offline SAM translation
bash scripts/deploy.sh      # everything: Guardrail, secrets, sam deploy, seed, Cognito user, webhook
make web                    # web app on http://127.0.0.1:5173
python scripts/run_now.py   # start tonight's runs by hand
```

Before the first deploy, follow [docs/DEPLOY_ACCESS.md](docs/DEPLOY_ACCESS.md) (Bedrock access, Telegram bot, AWS profile).

## AI coding tools

Claude was used for planning, code and docs in this repo, and its commits carry a co-author trailer. All code was reviewed and run by the team.

## Docs
| Doc | What's in it |
|---|---|
| [docs/PLAN.md](docs/PLAN.md) | Scope, hour-by-hour plan, roles, definition of done |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Diagram, services and why, data model, frost rule, guardrails |
| [docs/TESTING.md](docs/TESTING.md) | Manual test plan for the bot, web app and video shots |
| [docs/DEPLOY_ACCESS.md](docs/DEPLOY_ACCESS.md) | One-command deploy, and how to give Claude access |
| [docs/AWS_SETUP.md](docs/AWS_SETUP.md) | Every AWS setup step, in order |
| [docs/SCORING.md](docs/SCORING.md) | Checklist to score top on every judging criterion |
| [docs/ISSUES.md](docs/ISSUES.md) | All 20 issues and owners |
| [docs/CONTRACTS.md](docs/CONTRACTS.md) | Input and output of every state machine step |
| [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | video script and shot list |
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

## License
MIT. See [LICENSE](LICENSE).

## Data credits
Weather data by [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0).
