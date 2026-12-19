# Paala Pehredaar: writeup (draft)

Submission text for WeMakeDevs × AWS Winter Hacks. Items marked TODO need real results before submitting. Do not publish claims that the video does not show.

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
See the build status table in the README. TODO: update on Sunday from what the video shows.

## Field run
TODO: only if real farmers consent and it happens. State the number of farmers and nights, and that it shows the loop works, not that it reduces losses.

## AI coding tools used
- Claude (Anthropic) and Gemini / Antigravity for architecture planning, backend/frontend implementation, unit tests, and documentation.
- GitHub Copilot / CodeRabbit for automated PR checks.
- All code was reviewed, tested (154 backend pytest tests + 13 frontend vitest tests), and deployed to AWS by the team.

## Credits and licences
- Weather data by [Open-Meteo.com](https://open-meteo.com) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Confirmed under [Open-Meteo Terms of Use](https://open-meteo.com/en/terms): free API access (including the Historical Forecast API used for the Jan 2023 replay) is permitted for non-commercial, educational, and hackathon/research projects with visible attribution (`Weather data by Open-Meteo.com`).
- AWS SAM CLI, Powertools for AWS Lambda, and Cedar are open source.

## Team
Aditya Kumar Singh, Sharad Polackal Sunil, Aditya Raj Gupta.
