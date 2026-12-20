# Paala Pehredaar: writeup (draft)

Submission text for WeMakeDevs × AWS Winter Hacks. Nothing here is claimed unless the demo video shows it.

Demo video: see the link at the top of the README.

## Problem
One clear, still winter night below about 2 °C can destroy a potato or mustard field in north India. The fix is cheap, a light irrigation before about 10 PM, because wet soil holds heat. The hard part is knowing, that same evening, whether tonight is a frost night for one particular field.

Reported frost losses in north India:
- [Ground frost causes damage to potato, vegetable crops in North India](https://www.downtoearth.org.in/agriculture/ground-frost-causes-damage-to-potato-vegetable-crops-in-north-india-87298) (Down To Earth)
- [Frost damages mustard, vegetable crops; farmers seek relief](https://www.tribuneindia.com/news/haryana/frost-damages-mustard-vegetable-crops-farmers-seek-relief/) (The Tribune, Haryana)
- [Frost threatens crops as state faces severe cold wave conditions](https://www.tribuneindia.com/news/haryana/frost-threatens-crops-as-state-faces-severe-cold-wave-conditions/) (The Tribune, Haryana)

## Who it is for
Balwinder, 52, grows potato and mustard on 4 acres near Hisar, Haryana. He gets a Hindi voice note at 5:30 PM. If he can't irrigate, a neighbour is asked.

## The hard part
The forecast grid is kilometres wide and low-lying fields run colder. A fixed rule decides the risk, and each village's correction is learned from the 7 AM "पाला दिखा?" answers.

## How AWS is used
Step Functions holds one execution per farmer and waits for the reply with `waitForTaskToken`. EventBridge Scheduler triggers runs in IST. Bedrock Nova Lite rewords advice behind a Guardrail, and a number check falls back to a template. Polly speaks Hindi, and Cedar decides what an escalation contact may see. DynamoDB, S3, API Gateway, CloudWatch and X-Ray support it, all deployed with SAM. Spoken Hindi replies through Transcribe are built, but the organisation policy on our AWS account blocks Transcribe, so we did not demonstrate them: farmers reply with buttons. Full table in the README.
Code decides, AI only words: Bedrock never makes the frost call.

## What works today
Shown in the demo video, running on AWS in `ap-southeast-2`:
- **Judge mode:** a real Step Functions run: forecast fetch, the frost rule (0.8 °C adjusted minimum, so frost), Bedrock wording in Hindi behind a Guardrail, the Polly voice note, a wait for the farmer, escalation, and the night recorded.
- **Two real phones on Telegram:** the farmer gets a Hindi voice note and two buttons; after "can't", a neighbour gets an alert with only the village and the risk, and the farmer is told who is coming. Cedar allowed that alert and nothing more.
- **AWS console:** the Step Functions execution paused on `SendAndWait` and moving to Escalate, Cedar logs, the EventBridge schedules (17:30 and 07:00 IST), and the CloudWatch dashboard.
- **07:00 morning check:** the "पाला दिखा?" prompt, and the village offset in DynamoDB (`offsetC` −0.5 °C).
- **Replay:** the 16–17 Jan 2023 Haryana frost night, hour by hour, with no login.

Not shown, so not claimed: spoken Hindi replies (Transcribe is blocked by our account's organisation policy; farmers reply with buttons) and the KVK console signed in.

## Field run
No field run with real farmers happened. The loop was tested end to end by the team on two real phones through Telegram, as shown in the video. It has not been shown to reduce crop losses, and it is not an IMD advisory.

## AI coding tools used
- Claude (Anthropic) and Gemini / Antigravity for architecture planning, backend/frontend implementation, unit tests, and documentation.
- GitHub Copilot / CodeRabbit for automated PR checks.
- The demo video narration was recorded by the team. The video was assembled with Claude (animation scenes drawn in code, clips composed with ffmpeg). The in-app Hindi voice notes are Amazon Polly.
- All code was reviewed, tested (155 backend pytest tests plus frontend vitest tests), and deployed to AWS by the team.

## Credits and licences
- Weather data by [Open-Meteo.com](https://open-meteo.com) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Confirmed under [Open-Meteo Terms of Use](https://open-meteo.com/en/terms): free API access (including the Historical Forecast API used for the Jan 2023 replay) is permitted for non-commercial, educational, and hackathon/research projects with visible attribution (`Weather data by Open-Meteo.com`).
- AWS SAM CLI, Powertools for AWS Lambda, and Cedar are open source.

## Team
Aditya Kumar Singh, Sharad Polackal Sunil, Aditya Raj Gupta.
