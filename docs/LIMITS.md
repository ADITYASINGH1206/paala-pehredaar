# Honest limits and risks

This list goes in the README word for word.

## Limits we state
- The forecast is a model grid, not a reading from the farmer's field; low-lying fields can be colder.
- The frost thresholds are agro-meteorology rules of thumb that the village correction adjusts; they are not validated.
- It is not an IMD advisory. Official IMD and KVK advice comes first.
- The replay uses forecasts as issued that night; we claim no prevented crop loss.
- The demo uses Telegram, because SMS to Indian numbers needs DLT sender registration. The real-world channel would be WhatsApp or an IVR call.
- The field run is a handful of farmers over a few nights; it shows the loop works, not that it reduces losses.

## Risks and fallbacks
| Risk | Fallback |
|---|---|
| Bedrock access delayed on a new account | Labelled template wording; Polly still speaks it |
| CloudFront blocked on a new account | Amplify Hosting |
| No frost night during the event | Replay page carries the demo |
| Open-Meteo rate limit or outage | Forecast cache in S3; replay from cache |
| Loop not done by Friday night | Cut map polish; the loop is the product |
| Transcribe misreads Hindi | Buttons stay primary; voice is extra |
| Organisation policy on the AWS account blocks Transcribe (this happened) | Buttons are the reply path; spoken replies are built but not claimed or shown |
| Repo history questioned | Repo created on 17 Dec; small, frequent commits |
