# Demo video plan (2:50)

Narration is in `narration.txt`, spoken by Amazon Polly (voice Matthew), made with `scripts/make_voiceover.sh`.
Rule: every claim in the narration must be on screen. Cut a line if its shot fails.

| Time | Scene | Picture | Source |
|---|---|---|---|
| 0:00-0:14 | 01 hook | Night scene, 17:30 to 07:00, green field vs frosted field, caption "illustration" | Animated by Claude (from the live homepage scene) |
| 0:14-0:30 | 02 hard part | Grid cell several km wide vs a low field; "code decides, AI only words" | Animated by Claude |
| 0:30-1:00 | 03 judge | Judge mode: Start, stamps, Polly audio, tap "can't", Escalated, Recorded | Existing clip, A_full 0:55-2:05, waiting sped up |
| 1:00-1:30 | 04 phones | Two phones side by side: voice note and buttons, neighbour alert, "I'll help", farmer told | **New recording R1** |
| 1:30-2:00 | 05 console | Step Functions paused then Escalate, Cedar allow/deny log, EventBridge schedule, CloudWatch dashboard, template | **New recording R2** (at least 25 s) |
| 2:00-2:15 | 06 morning | "Did you see frost?", answer, village offset changing | **New recording R3** (only if the offset really moves) |
| 2:15-2:30 | 07 replay | Replay page, Jan 2023 night | Existing clip, A_full 2:05-2:25 |
| 2:30-2:50 | 08 close | On AWS page, cost, limits line, team card | Existing clip A_full 2:25-2:45 + end card |

## Recordings still needed (Mac: Cmd+Shift+5; phones: built-in screen recording)
- **R1 phones (about 90 s, record both):** farmer phone in Hindi: run `python3 scripts/run_now.py --stage demo --profile paala --timeout 120` (set `demoNight` to `cold` first); show the voice note playing, the two buttons, tap "नहीं कर सकता". Neighbour phone: the alert, tap "मैं मदद करूँगा 🤝"; back on the farmer phone: "… आज रात सिंचाई में मदद के लिए आ रहे हैं". Only the bot chat on screen, so other chats are not shown.
- **R2 AWS console (about 60 s):** Step Functions execution (graph with the wait, then Escalate); CloudWatch Logs with the Cedar allow and deny lines; EventBridge Scheduler with the 17:30 and 07:00 schedules; CloudWatch dashboard `paala-night`; DynamoDB `villages` item. Hide the account menu (top right) so the account ID is not shown.
- **R3 morning (about 30 s, Sunday after 07:00):** the "पाला दिखा?" message, tap the answer, then the village item or map card showing its offset. If the offset does not move, skip this scene and I will cut the line.
- **R4 KVK console signed in (about 20 s, optional):** sign in as `kvk-hisar`, open an escalation. Type the password off-screen or use paste so it is not shown, and rotate it afterwards.

## Notes on the clips we already have
- The 3:20 clip's Telegram Web part shows other people's chats in the sidebar; do not use it. R1 replaces it.
- The Judge page shows the execution ARN with the AWS account ID; I will blur that line.
- Clips are AV1, 2940 px wide, no sound; they are re-encoded to 1920x1080, 30 fps.

## What Claude builds
1. Two animated scenes (01, 02) and the end card, rendered as video at 1920x1080.
2. The edit: cut each clip, speed up the waiting parts, line up each scene with its narration, add English subtitles from `narration.txt`, join, export one mp4 under 2:50.
3. A subtitle file (.srt) for YouTube.

## Order of work
Tonight: run `AWS_PROFILE=paala bash scripts/make_voiceover.sh`; I time the animated scenes to the audio.
Sunday morning: R3 after 07:00. Late morning: R1, R2 (and R4). Early afternoon: I assemble; you check it; upload unlisted to YouTube, check it signed out.
