# Issues and ownership

20 issues, split 40 / 40 / 20 by count. Each issue has the same goal, tasks and definition of done as on GitHub.

| Person | Issues | Share |
|---|---|---|
| Aditya Kumar Singh (@ADITYASINGH1206) | 8 | 40% |
| Sharad Polackal Sunil (@sharadpolackalsunil) | 8 | 40% |
| Aditya Raj Gupta (@AdityaRaj1304) | 4 | 20% |

| # | Day | Title | Owner |
|---|---|---|---|
| 1 | Thu | Infra: SAM project skeleton, AWS account setup and CI | @ADITYASINGH1206 |
| 2 | Thu | Data: DynamoDB tables and seed farmers/villages | @ADITYASINGH1206 |
| 3 | Thu | Core: Step Functions frost-night state machine with task-token wait | @ADITYASINGH1206 |
| 4 | Thu | Scheduling: EventBridge Scheduler 17:30 and 07:00 IST + per-farmer fan-out | @ADITYASINGH1206 |
| 5 | Fri | AI: Bedrock Nova Lite wording with Guardrail, number check and template fallback | @ADITYASINGH1206 |
| 6 | Fri | Privacy: Cedar policies for escalation visibility | @ADITYASINGH1206 |
| 7 | Sat | Observability and cost: dashboard, alarms, X-Ray, Budgets, cost per farmer | @ADITYASINGH1206 |
| 8 | Sun | Submission: README, writeup, demo video and final checks | @ADITYASINGH1206 |
| 9 | Thu | Forecast: Open-Meteo fetch Lambda with S3 cache | @sharadpolackalsunil |
| 10 | Thu | Core: frost risk rule engine with tests | @sharadpolackalsunil |
| 11 | Fri | Calibration: 07:00 'पाला दिखा?' check updates village offsets | @sharadpolackalsunil |
| 12 | Thu | Telegram: bot webhook via API Gateway, buttons and task-token resume | @sharadpolackalsunil |
| 13 | Thu | Voice: Polly Hindi voice notes sent on Telegram | @sharadpolackalsunil |
| 14 | Sat | Voice in: Transcribe Hindi voice replies into intents | @sharadpolackalsunil |
| 15 | Fri | Escalation Lambda and the real-farmer field run | @sharadpolackalsunil |
| 16 | Fri | Replay: freeze a real Jan 2023 frost night from the Historical Forecast API | @sharadpolackalsunil |
| 17 | Thu | Web: React app scaffold on Amplify Hosting (Hindi + English) | @AdityaRaj1304 |
| 18 | Thu | Web: farm map and tonight's risk card with data freshness | @AdityaRaj1304 |
| 19 | Fri | Web: no-login replay page for judges | @AdityaRaj1304 |
| 20 | Fri | Web: Cognito sign-in and KVK volunteer console | @AdityaRaj1304 |

---

## #1 Infra: SAM project skeleton, AWS account setup and CI

**Owner:** @ADITYASINGH1206 · **Day:** Thu · **Labels:** infra, aws

**Goal:** One `sam deploy` stands up the stack in ap-south-1, and CI runs tests on every PR.

**Tasks**
- [ ] Follow docs/AWS_SETUP.md steps 0–5 (Budgets $20, Identity Center users, Bedrock access request)
- [ ] `infra/template.yaml` with Globals (python3.12, arm64, Powertools layer, X-Ray, tags project=paala-pehredaar)
- [ ] `samconfig.toml` for stage `dev`
- [ ] GitHub Actions: ruff + pytest on PR, `sam validate --lint`
- [ ] Stack outputs: ApiUrl, StateMachineArn, AudioBucket

**Done when:** `sam deploy --no-fail-on-empty-changeset` is green from a clean checkout; CI passes on a PR.

## #2 Data: DynamoDB tables and seed farmers/villages

**Owner:** @ADITYASINGH1206 · **Day:** Thu · **Labels:** backend, data

**Goal:** Farmers, Villages, Nights and Tokens tables exist with the schema in docs/ARCHITECTURE.md.

**Tasks**
- [ ] Four on-demand tables in the template; TTL on Tokens.expiresAt
- [ ] `backend/seed/villages.json` (Hisar-area villages with lat/lon) and `farmers.json` (demo + field-run farmers)
- [ ] `scripts/seed.py` idempotent loader
- [ ] Repository helpers in `backend/src/common/store.py`

**Done when:** Seed loads twice without duplicates; helpers unit-tested with moto.

## #3 Core: Step Functions frost-night state machine with task-token wait

**Owner:** @ADITYASINGH1206 · **Day:** Thu · **Labels:** backend, aws, core

**Goal:** One Standard execution per farmer runs fetch → rule → word → speak → send-and-wait → escalate/log.

**Tasks**
- [ ] ASL in `infra/statemachine/frost_night.asl.json`
- [ ] `waitForTaskToken` state with HeartbeatSeconds=2700 (45 min)
- [ ] Branches: irrigated → log; cant/timeout → Escalate → log; NONE → log
- [ ] Retries with backoff on every Lambda task; Catch to a failure log
- [ ] X-Ray tracing on

**Done when:** A test execution pauses at the wait, resumes on SendTaskSuccess, and escalates on timeout (shortened to 2 min in dev).

## #4 Scheduling: EventBridge Scheduler 17:30 and 07:00 IST + per-farmer fan-out

**Owner:** @ADITYASINGH1206 · **Day:** Thu · **Labels:** backend, aws

**Goal:** Every farmer gets one execution at 17:30 and one morning check at 07:00, in Asia/Kolkata time.

**Tasks**
- [ ] Two schedules with ScheduleExpressionTimezone=Asia/Kolkata
- [ ] Fan-out Lambda: query Farmers, StartExecution per farmer with idempotent name `<farmerId>-<date>`
- [ ] Manual trigger script `scripts/run_now.py` for demos

**Done when:** Schedules visible in console; a manual run starts one execution per seeded farmer, and re-running does not duplicate.

## #5 AI: Bedrock Nova Lite wording with Guardrail, number check and template fallback

**Owner:** @ADITYASINGH1206 · **Day:** Fri · **Labels:** backend, ai, aws

**Goal:** Bedrock rewords the rule's decision in simple Hindi; it can never change the decision or invent a number.

**Tasks**
- [ ] Converse API with `apac.amazon.nova-lite-v1:0` and guardrail ID/version from params
- [ ] Prompt in `backend/prompts/word_v1.md` (versioned)
- [ ] Number check: every number in output must be in the facts object, else template
- [ ] Hindi + English templates in `backend/src/word/templates.py`
- [ ] Metric: WordingFallbacks

**Done when:** Tests show a hallucinated number falls back to the template; output always includes forecast time and अनुमान.

## #6 Privacy: Cedar policies for escalation visibility

**Owner:** @ADITYASINGH1206 · **Day:** Fri · **Labels:** backend, security, aws-oss

**Goal:** A neighbour or volunteer sees only what Cedar allows: tonight's alert and village, never history or exact location.

**Tasks**
- [ ] `backend/policies/escalation.cedar` + schema
- [ ] Evaluate with cedarpy in the escalation and read-API Lambdas
- [ ] Log every allow/deny decision with principal, action, resource
- [ ] A small deny demo for the video (neighbour requests farmer history)

**Done when:** Unit tests cover allow and deny cases; deny is visible in CloudWatch Logs.

## #7 Observability and cost: dashboard, alarms, X-Ray, Budgets, cost per farmer

**Owner:** @ADITYASINGH1206 · **Day:** Sat · **Labels:** infra, observability

**Goal:** We can prove the system runs safely and cheaply.

**Tasks**
- [ ] Powertools Logger/Tracer/Metrics in all Lambdas (namespace PaalaPehredaar)
- [ ] CloudWatch dashboard `paala-night`: alerts sent, replies, escalations, fallbacks, rule latency
- [ ] Alarms: Lambda errors, failed executions, escalations > 5/night
- [ ] Budgets alarm confirmed
- [ ] `docs/COST.md`: cost per farmer per night from actual usage

**Done when:** Dashboard populated after the field run; cost figure in README.

## #8 Submission: README, writeup, demo video and final checks

**Owner:** @ADITYASINGH1206 · **Day:** Sun · **Labels:** docs, submission

**Goal:** A submission that scores on every criterion and breaks no rule.

**Tasks**
- [ ] README: tagline, live links, Mermaid diagram, service table with 'without it' column, honesty section, run-it-yourself
- [ ] Writeup: problem, the hard part, build, where AWS fits, AI coding tools used, credits and licences
- [ ] Edit the 2:50 video per docs/DEMO_SCRIPT.md, English subtitles
- [ ] YouTube unlisted, opens signed out
- [ ] Walk docs/SCORING.md checklist; submit by 22:00 IST Sun

**Done when:** Form submitted; every link opens signed out.

## #9 Forecast: Open-Meteo fetch Lambda with S3 cache

**Owner:** @sharadpolackalsunil · **Day:** Thu · **Labels:** backend, data

**Goal:** Hourly night forecast for each farm point, with issue time and grid distance recorded.

**Tasks**
- [ ] Open-Meteo forecast API: temperature_2m, dew_point_2m, relative_humidity_2m, cloud_cover, wind_speed_10m, soil_temperature_0cm, timezone=Asia/Kolkata
- [ ] Cache raw response to S3 `forecast/<date>/<lat>_<lon>.json`; reuse within 3 h
- [ ] Record forecastIssuedAt and grid distance (returned lat/lon vs farm)
- [ ] Retries and timeouts; fall back to cache

**Done when:** Unit tests with recorded fixtures; a live fetch for Hisar returns tonight's 00–07 hours.

## #10 Core: frost risk rule engine with tests

**Owner:** @sharadpolackalsunil · **Day:** Thu · **Labels:** backend, core

**Goal:** A deterministic, explainable NONE / WATCH / FROST decision per farmer per night.

**Tasks**
- [ ] Implement the rule in docs/ARCHITECTURE.md in `backend/src/rule/frost.py`
- [ ] Return risk, hours at risk, and a reason string listing the inputs that triggered it
- [ ] Apply village offset
- [ ] Table-driven tests incl. edge cases (cloudy cold night, windy night, ground frost only)
- [ ] Tune thresholds against the Jan 2023 replay night

**Done when:** ≥ 15 test cases pass; the replay night is FROST for the reported villages.

## #11 Calibration: 07:00 'पाला दिखा?' check updates village offsets

**Owner:** @sharadpolackalsunil · **Day:** Fri · **Labels:** backend, core

**Goal:** Morning answers from every farmer, every night, correct each village's threshold.

**Tasks**
- [ ] 07:00 message with हाँ / नहीं buttons to every farmer
- [ ] Store frostSeen on the Nights row
- [ ] Calibration Lambda: majority vote per village vs our call; ±0.5 °C step, clamp ±3 °C
- [ ] Audit trail: each offset change with date, votes, previous and new value

**Done when:** Test shows the offset moves after a missed frost; the web map reflects it.

## #12 Telegram: bot webhook via API Gateway, buttons and task-token resume

**Owner:** @sharadpolackalsunil · **Day:** Thu · **Labels:** backend, integration

**Goal:** Farmers talk to the system on Telegram; their button press resumes the waiting execution.

**Tasks**
- [ ] HTTP API route POST /telegram; verify secret token header
- [ ] /start onboarding: name, village, crops, neighbour, consent
- [ ] Inline buttons: सिंचाई कर दी / नहीं कर सकता; store token↔farmer in Tokens
- [ ] SendTaskSuccess with the reply; idempotency on update_id (Powertools)
- [ ] Bot token from SSM

**Done when:** Pressing a button on a real phone moves the Step Functions execution forward.

## #13 Voice: Polly Hindi voice notes sent on Telegram

**Owner:** @sharadpolackalsunil · **Day:** Thu · **Labels:** backend, aws

**Goal:** Every alert reaches the farmer as a Hindi voice note plus text.

**Tasks**
- [ ] SynthesizeSpeech: Kajal neural, hi-IN, OGG/Opus output
- [ ] Store to S3 `audio/<farmerId>/<date>.ogg`
- [ ] sendVoice to Telegram with the text as caption
- [ ] Keep under 30 s

**Done when:** A real phone plays the voice note; text and voice say the same thing.

## #14 Voice in: Transcribe Hindi voice replies into intents

**Owner:** @sharadpolackalsunil · **Day:** Sat · **Labels:** backend, aws

**Goal:** A farmer can just speak his reply instead of tapping.

**Tasks**
- [ ] On a Telegram voice message, download OGG to S3
- [ ] Transcribe job hi-IN; poll or use a Step Functions wait
- [ ] Intent parser: irrigated / cant / frost_yes / frost_no / unknown (keyword lists in Hindi + Hinglish)
- [ ] Unknown → ask again with buttons
- [ ] Tests on 10 sample transcripts

**Done when:** A spoken 'पानी लगा दिया' resumes the execution as irrigated.

## #15 Escalation Lambda and the real-farmer field run

**Owner:** @sharadpolackalsunil · **Day:** Fri · **Labels:** backend, field-run

**Goal:** When a farmer can't irrigate, a neighbour or KVK volunteer gets a limited alert; and we run it with real farmers.

**Tasks**
- [ ] Escalation message to neighbour (Cedar-checked) with village and tonight's risk only
- [ ] No double escalation per night
- [ ] Recruit 3–5 real farmers with consent; onboard them Fri
- [ ] Field run Sat evening and Sun morning; record replies (anonymised) for the README

**Done when:** A real 'can't' produces a real neighbour alert; field-run numbers recorded.

## #16 Replay: freeze a real Jan 2023 frost night from the Historical Forecast API

**Owner:** @sharadpolackalsunil · **Day:** Fri · **Labels:** backend, data, demo

**Goal:** Judges can watch the system decide a real past frost night using only what was forecast then.

**Tasks**
- [ ] Pick the night from Jan 2023 Haryana ground-frost reports (cite sources)
- [ ] Fetch as-issued forecasts from Open-Meteo Historical Forecast API for the seeded villages
- [ ] Run the rule; store inputs and outputs to S3 `replay/2023-01-xx.json`
- [ ] Read endpoint GET /replay/{date}

**Done when:** Replay JSON committed to S3 and served by the API; rule output matches the reported frost villages.

## #17 Web: React app scaffold on Amplify Hosting (Hindi + English)

**Owner:** @AdityaRaj1304 · **Day:** Thu · **Labels:** frontend

**Goal:** A live, mobile-first web app deployed from main.

**Tasks**
- [ ] Vite + React + TypeScript + Tailwind in `frontend/`
- [ ] `frontend/amplify.yml`; connect Amplify to main
- [ ] Hindi/English strings (reuse KabadiConnect's translations pattern), Mukta font, 44 px targets
- [ ] Env vars for API URL, Cognito and map

**Done when:** Amplify URL loads on a phone; language toggle works.

## #18 Web: farm map and tonight's risk card with data freshness

**Owner:** @AdityaRaj1304 · **Day:** Thu · **Labels:** frontend, aws

**Goal:** A map of villages coloured by tonight's risk, each card honest about its data.

**Tasks**
- [ ] Amazon Location map (MapLibre) with village pins
- [ ] Risk card: NONE/WATCH/FROST, min temp, hours at risk, village offset
- [ ] Freshness line: forecast issued time, grid distance, 'अनुमान / estimate'
- [ ] Village search via Location place index

**Done when:** Map shows live risk from the API; freshness shown on every card.

## #19 Web: no-login replay page for judges

**Owner:** @AdityaRaj1304 · **Day:** Fri · **Labels:** frontend, demo

**Goal:** One click plays the real Jan 2023 frost night hour by hour.

**Tasks**
- [ ] Route /replay; fetch GET /replay/{date}
- [ ] Play/pause timeline 17:30 → 07:00: decision, message sent, replies, escalations
- [ ] Label clearly 'recorded night, forecasts as issued then'
- [ ] Link from the landing page

**Done when:** Opens signed out on a phone and plays the whole night.

## #20 Web: Cognito sign-in and KVK volunteer console

**Owner:** @AdityaRaj1304 · **Day:** Fri · **Labels:** frontend, aws, security

**Goal:** A volunteer signs in and sees tonight's escalations for their village only.

**Tasks**
- [ ] Amplify Auth / Cognito user pool sign-in
- [ ] Console: tonight's escalations, acknowledge button
- [ ] Calls read API with JWT; Cedar decides what's returned
- [ ] Demo user `kvk-hisar`

**Done when:** Volunteer sees only their village's escalations; acknowledge is recorded.
