# Paala Pehredaar · पाला पहरेदार

**A frost-night guard for potato and mustard farmers.** At 5:30 PM a farmer gets a Hindi voice note: is tonight a frost night for *his* field? If he can't irrigate, a neighbour is asked to help. At 7 AM he's asked "पाला दिखा?" — and that answer teaches his village's frost threshold for the next night.

Built for **WeMakeDevs × AWS Winter Hacks** (17–20 Dec 2026), on AWS in `ap-south-1`.

> **The hard part:** deciding whether tonight is a frost night for one field when the forecast grid is kilometres wide and low-lying fields run colder — then learning each village's correction from the farmers' 7 AM answers.

**Status:** in progress during the event. Live links, video and results will be added here.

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
