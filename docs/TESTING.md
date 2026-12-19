# Testing before submission

Automated tests run in CI on every PR: backend (ruff, pytest, cfn-lint, SAM translation) and frontend (eslint, tsc, vitest). This file is the manual part, which must happen on the deployed stack. Tick each box and note who checked it.

First run `bash scripts/deploy.sh` (re-seeds, adds the judge farmers, sets the bot menu), then restart `npm run dev`.

Each evening run is named after the farmer and date, so a second test run needs a new date: add `--date 2026-12-20`, `--date 2026-12-21`, and so on.

## 1. Telegram bot (use two phones: farmer and neighbour)

| # | Do | Expect | ✓ |
|---|---|---|---|
| 1 | Phone A: `/start`, type a name | Village buttons appear | |
| 2 | Tap a village, type `आलू, सरसों`, type `नहीं` | Consent buttons हाँ / नहीं appear | |
| 3 | Tap हाँ | "पंजीकरण पूरा" with `/aaj /invite /madad` | |
| 4 | Tap the village button again | "यह बटन अब मान्य नहीं है।" | |
| 5 | `/madad` | Full help text | |
| 6 | `/aaj` | Tonight's risk with temperature, hours and "अनुमान" | |
| 7 | `/invite`, open the link on phone B, sign up | Phone A: "… जी अब आपके सहायक हैं" | |
| L1 | Phone A: `/lang`, tap English | "Language set to English ✅"; `/madad` and `/aaj` now in English | |
| L2 | Run step 8 again with a new `--date` while A is on English | English text and English buttons ("I irrigated ✅" / "I can't ❌"), no voice note | |
| L3 | Tap "I can't ❌" with phone B on English | Phone B gets "Help request · …" with an "I will help 🤝" button | |
| L4 | `/lang`, tap हिन्दी | Back to Hindi, with the Hindi voice note on the next run | |
| 8 | `python3 scripts/run_now.py --stage dev --profile paala --timeout 120` | Phone A: voice note + text + two buttons (only if tonight is WATCH/FROST; else set the farmer's `demoNight` to `cold` in DynamoDB) | |
| 9 | Tap **सिंचाई कर दी** | Ack message; execution in console goes to RecordNight | |
| 10 | Run again with a new `--date`, tap **नहीं कर सकता** | Phone B gets the help alert with **मैं मदद करूँगा 🤝** | |
| 11 | Phone B taps it | Phone A: "… जी आज रात सिंचाई में मदद के लिए आ रहे हैं" | |
| 12 | Run again (new `--date`) and send a voice note "मैंने पानी लगा दिया" | **Known: Transcribe is blocked by the account's organisation policy.** The bot answers "आवाज़ स्पष्ट समझ नहीं आई" with the buttons; tap one and the run resumes. Not shown in the video | |
| 13 | Run again (new `--date`) and stay silent 2 minutes | Escalation fires on timeout | |
| 14 | Trigger the morning check (`run_now.py --kind morning`) and tap हाँ | Village offset moves by −0.5 °C (DynamoDB `villages`) | |
| 15 | `/stop` | Farmer `active=false`; the next 17:30 skips him | |

## 2. Web app (signed-out window, and on a phone)

| # | Check | ✓ |
|---|---|---|
| 1 | Homepage: "AWS live" pill is green | |
| 2 | Scroll through the night scene: clock runs 17:30 → 07:00, dry field frosts | |
| 3 | Hindi toggle and Day/Night toggle on every page, remembered after reload | |
| 4 | Tonight: after a 17:30 run, villages show live risk (not "Preview data") | |
| 5 | Judge mode: Start → stamps appear → audio plays → tap नहीं कर सकता → Escalated → Recorded | |
| 6 | Judge mode: press Start twice quickly → the second says to wait | |
| 7 | Replay plays the Jan 2023 night | |
| 8 | Console: sign in as `kvk-hisar`, set a new password, see only Hisar escalations, Acknowledge works | |
| 9 | Farmer's phone simulation: both branches and the 07:00 step | |
| 10 | Mobile width (375 px): nothing overflows, buttons are thumb-sized | |

## 3. AWS console shots for the video

- Step Functions: an execution graph paused on `SendAndWait`, then one that went through `Escalate`
- CloudWatch dashboard `paala-night` with real metrics
- Bedrock Guardrail `paala-guardrail`
- DynamoDB `villages` item showing `offsetC` history
- Budgets alarm

## 4. Before submitting

- [ ] Amplify URL opens signed out, Judge mode works there
- [ ] README build table matches what the video shows
- [ ] `docs/SUBMISSION.md` checklist complete
