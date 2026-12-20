# Scoring checklist — top on every criterion

Weights are from our Environmental Hacks marksheet (Winter publishes the same five criteria but no weights). KabadiConnect scored 26/30; 3 of the 4 lost marks were AWS usage.

## AWS usage — 10 / 10
Judge on KabadiConnect: "AWS usage is also decent" (7/10). That was a standard serverless stack around one Bedrock call. Winners put AWS inside the product's logic.
- [ ] Step Functions `waitForTaskToken` loop with timeout and escalation branch — the product *is* this state machine
- [ ] EventBridge Scheduler in `Asia/Kolkata` time zone
- [ ] Polly Hindi out. Transcribe Hindi in is built but blocked by the account's organisation policy: do not claim it
- [ ] Bedrock Nova Lite behind a Guardrail, with our number check and template fallback
- [ ] Cedar (AWS open source) deciding escalation visibility, with a visible deny in the video
- [ ] Cognito volunteer sign-in
- [ ] Amazon Location map and search
- [ ] CloudWatch dashboard, alarms, X-Ray traces, Budgets alarm
- [ ] AWS SAM CLI + Powertools (AWS open source) named correctly
- [ ] README service table with a "without it" column
- [ ] Video: ≥ 25 s in the AWS console — Step Functions graph paused on the wait, Cedar deny, dashboard
- [ ] Cost per farmer per night stated

## Idea & impact — 8 / 8
Judge on KabadiConnect: "The idea of the project is not unique" (7/8).
- [ ] Not one of the organisers' six examples; not "a crop advisory app"
- [ ] One person, one night, one decision: irrigate before 10 PM or not
- [ ] Evidence of real losses cited in the writeup (Down To Earth, Tribune, weather.com)
- [ ] "The hard part" sentence in the writeup and in the first 30 s of the video
- [ ] Field run with 3–5 real farmers during the event (frost season), with their consent

## Execution — 4 / 4
"Not perfect, not polished. Working."
- [ ] Whole loop works end to end by Friday 24:00
- [ ] Unit tests for rule, calibration, intent parsing; CI runs them
- [ ] No feature in the video that doesn't work live
- [ ] Idempotent webhook (Telegram retries) and no double escalation

## Demo video — 4 / 4
- [ ] under 3:00, YouTube unlisted, opens signed out
- [ ] Real phones, real Telegram, real Hindi audio with English subtitles
- [ ] Replay of the real Jan 2023 night
- [ ] Shows who it's for, what it does, where AWS fits (the three things the brief asks)

## Design & usability — 4 / 4
- [ ] Farmer needs zero setup beyond pressing Start in Telegram
- [ ] Two buttons, Hindi first
- [ ] Judge path: replay page with no login, one click to play the night
- [ ] Every number shows its freshness and "estimate"
- [ ] Mobile-first web app, 44 px touch targets, Hindi + English

## Rules that can sink us
- [ ] Repo created after 08:00 IST 17 Dec; history matches the event
- [ ] AI coding tools used are listed in the writeup
- [ ] Third-party code and data credited with licences (Open-Meteo CC BY 4.0)
- [ ] Submitted by 22:00 Sun, not 23:59
