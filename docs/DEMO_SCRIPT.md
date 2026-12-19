# Demo video — 2:50

Judges see only the video. If it isn't shown, it doesn't count.

| Time | On screen | Voice-over |
|---|---|---|
| 0:00–0:20 | Homepage scroll-through-the-night scene (`17:30 → 07:00`): watered field stays green while unwarned field frosts over + one cited loss figure | One clear night can wipe out a season. Light irrigation before 10 PM saves it. |
| 0:20–0:30 | "The hard part" sentence on screen | The forecast grid is kilometres wide; low fields run colder. |
| 0:30–0:55 | `/app/judge` live run: press Start → stamps appear (`FETCHED`, `FROST 0.8°C`, `BEDROCK`, `SPOKEN`), Polly Hindi voice note plays | Tonight's decision for *his* field, live on AWS. |
| 0:55–1:25 | Two real phones side by side: Balwinder gets the Telegram voice note + taps **नहीं कर सकता** → neighbour phone gets the Cedar-limited alert with **मैं मदद करूँगा 🤝** | It doesn't stop at an alert. |
| 1:25–1:55 | AWS console (≥ 25 s): Step Functions graph paused on `SendAndWait` then moving to `Escalate`, Transcribe `hi-IN` job, Cedar `DENY` for farmer history, CloudWatch `paala-night` dashboard | Where AWS carries the logic. |
| 1:55–2:15 | 7 AM check `"पाला दिखा?"` → हाँ; DynamoDB `villages` / map shows `offsetC` shift −0.5 °C | It learns each village's cold spots. |
| 2:15–2:35 | `/app/replay`: Jan 16, 2023 frost night with as-issued forecasts (no login) | Real data, not a mock-up. Try it without logging in. |
| 2:35–2:50 | `/app/aws` service table + cost per farmer (₹0.33/night) + honest limits line + team | Built on AWS, cheap enough for every village. Not an IMD advisory. |

## Shot list (record Sun 10:00–15:00)
- [ ] Homepage scroll-through-the-night (`/` → `#night`) with green `AWS live` pill
- [ ] `/app/judge` live run: Start → stamps → Polly audio → tap **नहीं कर सकता** → `ESCALATED` + `RECORDED`
- [ ] Two real phones side by side (farmer + neighbour), screen-recorded (voice note, button tap, neighbour alert + **मैं मदद करूँगा 🤝**)
- [ ] AWS console (≥ 25 s total):
  - Step Functions execution graph (`SendAndWait` paused + `Escalate` branch)
  - Transcribe `hi-IN` job list
  - Cedar `ALLOW` / `DENY` in CloudWatch Logs
  - CloudWatch `paala-night-dev` dashboard
  - DynamoDB `villages` item showing `offsetC` history
  - Budgets $20 alarm
- [ ] `/app/replay` full play-through (signed-out window)
- [ ] Upload unlisted to YouTube with English subtitles; verify in a signed-out browser
