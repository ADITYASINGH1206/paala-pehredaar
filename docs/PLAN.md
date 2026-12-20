> Original plan from 17 Dec. For what was actually built and shown, see the README build status and docs/WRITEUP.md.

# Paala Pehredaar (पाला पहरेदार) — build plan

**Frost-night guard for potato and mustard farmers.** At 5:30 PM a farmer gets a Hindi voice note on Telegram saying whether tonight is a frost night for *his* field. If he can't irrigate, or doesn't answer, a neighbour or KVK volunteer is asked to help. At 7 AM he's asked "पाला दिखा?" (frost seen?), and that answer corrects his village's frost threshold for the next night.

Event: WeMakeDevs × AWS **Winter Hacks**, Thu 17 Dec 2026 08:00 IST → Sun 20 Dec 2026 23:59 IST.
Team: Aditya Kumar Singh (@ADITYASINGH1206), Sharad Polackal Sunil (@sharadpolackalsunil), Aditya Raj Gupta (@AdityaRaj1304).

---

## 1. The person and the moment

Balwinder, 52, grows 4 acres of potato and mustard near Hisar, Haryana. Late December, 5:30 PM, clear sky, no wind. Hisar has recorded 1.7 °C minimums on frost nights. His tube-well power comes in a night rotation, so he must decide **now**: irrigate tonight or not.

> **The hard part:** deciding whether tonight is a frost night for one field when the forecast grid is kilometres wide and low-lying fields run colder — then learning each village's correction from the farmers' 7 AM answers.

This sentence opens the writeup and is said in the video's first 30 seconds.

## 2. Why this idea (decision record)

- Scored 38/40 in our three-round selection loop against 15 software-only ideas and the organisers' six examples (Fog Mode, Shaadi Seating, Clear Air Window, Andaaz Se, Blanket Run, Secret Santa).
- It has every trait of the past winners (Suraksha, Beacon, JunkSnap, Vayu, WristHeat): one named person at one moment, Hindi voice, a closed loop with escalation, a replay of a real past night, a hard technical core, code-decides/AI-words, honest limits.
- It's original. Our Env entry KabadiConnect lost a mark for "idea not unique"; no other team is likely to build this.
- Real, recorded losses with a cheap, time-critical fix: light irrigation the evening before frost (PAU, HAU and IMD agromet advisories all recommend it).

## 3. Scoring targets (see `SCORING.md`)

| Criterion | Max (Env weights) | KabadiConnect | Target | How |
|---|---|---|---|---|
| AWS usage | 10 | 7 | 10 | AWS *is* the logic: Step Functions task-token loop, Scheduler, Polly + Transcribe Hindi, Bedrock + Guardrail, Cedar, Cognito, observability, cost proof |
| Idea & impact | 8 | 7 | 8 | Original, real losses, one clear action, real farmers in a field run |
| Execution | 4 | 4 | 4 | Whole loop green by Friday night |
| Demo video | 4 | 4 | 4 | Real phones, real replay, ≥25 s of AWS console |
| Design & usability | 4 | 4 | 4 | Hindi first, two buttons, no-login replay for judges |

## 4. What we build (scope)

### Must have (the product)
1. **Forecast fetch** per farm point from Open-Meteo (temperature, dew point, humidity, cloud cover, wind, soil temp 0 cm), cached to S3.
2. **Frost rule** — deterministic, tested, explainable. Inputs: forecast min temperature, dew point, cloud cover, wind, soil temperature, plus the village offset. Output: `NONE | WATCH | FROST` and the hours at risk.
3. **5:30 PM loop** (Step Functions, one execution per farmer): fetch → decide → word (Bedrock) → speak (Polly Hindi) → send on Telegram → **wait for reply (task token, 45 min)** → escalate if "can't" or timeout → log.
4. **Escalation** to a neighbour / KVK volunteer with the farmer's consent, limited by a Cedar policy.
5. **7 AM check** "पाला दिखा? हाँ / नहीं" for every farmer, every night (frost or not), stored as ground truth.
6. **Village calibration** — the offset moves with the morning answers; shown in the demo.
7. **Replay** of a real frost night (Jan 2023, Haryana) using the Historical Forecast API's *as-issued* forecasts — the judges' no-login path.
8. **Web app** on Amplify: farm map, tonight's risk card with data freshness ("forecast issued 14:00, grid point 3.2 km away, estimate"), replay page.

### Depth (lifts AWS score; only after the loop is green)
9. **Transcribe (hi-IN)** voice replies → intent (irrigated / can't / frost yes / no).
10. **Cognito** sign-in for the KVK volunteer console.
11. **Observability & cost**: CloudWatch dashboard + alarms, X-Ray via Powertools, AWS Budgets alarm, cost per farmer per night in README.

### Stretch (only if everything above is green)
12. **Strands Agents** "Ask Pehredaar": free Hindi questions answered only from tools that read tonight's facts.
13. **Jhulsa** late-blight risk (JHULSACAST thresholds).

### Out of scope
SMS (needs DLT registration), WhatsApp (needs business verification), any hardware, any claim of prevented losses.

## 5. Hour-by-hour plan

Rule: no code before 08:00 IST Thu 17 Dec; repo history must match event dates. Commit small and often.

### Thu 17 Dec — "the rule works"
| Time (IST) | Aditya K S | Sharad | Aditya Raj |
|---|---|---|---|
| 08:00–11:00 | Repo, SAM skeleton, AWS setup (#1), Bedrock access request | Open-Meteo client + S3 cache (#9) | Vite + React app scaffold, Amplify hookup (#17) |
| 11:00–15:00 | DynamoDB model + seed (#2) | Frost rule + tests (#10) | Hindi/English strings, design tokens |
| 15:00–20:00 | Step Functions skeleton with task token (#3) | Telegram bot + webhook (#12) | Map with farm pins (#18) |
| 20:00–24:00 | Scheduler (#4), first deploy | Polly voice note (#13) | Risk card with freshness (#18) |
| **Gate** | `sam deploy` green; rule tests pass; a voice note reaches a phone |

### Fri 18 Dec — "the loop works end to end"
| Time | Aditya K S | Sharad | Aditya Raj |
|---|---|---|---|
| 08:00–13:00 | Bedrock wording + Guardrail + number check (#5) | Task-token resume from Telegram button (#12), escalation Lambda (#15) | Replay page skeleton (#19) |
| 13:00–19:00 | Cedar policy for escalation (#6) | 7 AM check + calibration (#11) | Replay page with real data (#19) |
| 19:00–24:00 | Full-loop test with real phones | Replay data: pick and freeze the Jan 2023 night (#16) | Cognito volunteer console (#20) |
| **Gate** | One real run: alert → "can't" → neighbour pinged → 7 AM answer → offset moved |

### Sat 19 Dec — "depth, polish, record"
| Time | Aditya K S | Sharad | Aditya Raj |
|---|---|---|---|
| 08:00–13:00 | Observability, Budgets, cost doc (#7) | Transcribe Hindi replies (#14) | Mobile polish, accessibility |
| 13:00–18:00 | Record AWS console shots | Real-farmer field run evening (#15) | Record phone screens |
| 18:00–24:00 | README + architecture (#8) | Bug bash | Bug bash; stretch only if green |
| **Gate** | Everything in the video works for real; first full video cut |

### Sun 20 Dec — "ship by 22:00"
| Time | All |
|---|---|
| 08:00–14:00 | Bug fixes only. Writeup, honesty section, AI-tools list, final README |
| 14:00–19:00 | Final video (≤ 2:50), English subtitles over Hindi |
| 19:00–21:00 | Upload to YouTube (unlisted), open it in a signed-out browser, make repo public if required by the form, check every link signed out |
| 21:00–22:00 | **Submit.** Buffer of 2 hours before the strict midnight deadline |

## 6. Roles (40 / 40 / 20)

| Person | Share | Owns |
|---|---|---|
| Aditya Kumar Singh | 40% (8 issues) | Infra & IaC, Step Functions loop, scheduling, Bedrock, Cedar, observability & cost, README/writeup/video edit |
| Sharad Polackal Sunil | 40% (8 issues) | Forecast & frost rule, calibration, Telegram, Polly, Transcribe, escalation & field run, replay data |
| Aditya Raj Gupta | 20% (4 issues) | Web app on Amplify, map & risk card, replay page, Cognito volunteer console |

Full issue list: `ISSUES.md`.

## 7. Definition of done (every issue)
- Merged to `main` via PR, reviewed by one teammate.
- Tests for any logic (rule, calibration, intents).
- Deployed with `sam deploy`; works on the live stack.
- If it's user-visible, it's in the video shot list (`DEMO_SCRIPT.md`). If the video can't show it, it doesn't count.

## 8. Working agreements
- Branch per issue: `feat/<issue#>-short-name`. PR title references the issue (`Closes #12`).
- Region `ap-south-1` (Mumbai); Bedrock via the `apac.` cross-region inference profile if Nova Lite isn't in Mumbai.
- Secrets in SSM Parameter Store (SecureString). Never commit `.env`.
- Everyone tags AWS resources `project=paala-pehredaar`.
- Daily sync 13:00 and 23:00 IST, 10 minutes, on the gates above.

## 9. Before you start (allowed prep, not code)
- [ ] All three verified as students on AWS Builder Center.
- [ ] 3–5 real farmers recruited through family or college contacts, consent to receive messages Dec 17–20.
- [ ] Telegram bot created via BotFather; token saved in a password manager.
- [ ] Frost replay night chosen (Jan 2023 Haryana mustard/chana ground frost).
