# Cost per farmer per night (`ap-south-1`, Mumbai)

Estimated unit cost for one farmer on a frost-alert night (17:30 run + voice note + reply + 07:00 check), using published `ap-south-1` on-demand rates (1 USD ≈ ₹85).

| Service | Usage per farmer-night | Est. USD | Est. INR (₹) |
|---|---|---|---|
| **Step Functions (Standard)** | ~10 state transitions (`$0.025 / 1,000`) | $0.00025 | ₹0.021 |
| **AWS Lambda (arm64, 256 MB)** | ~8 invocations × 400 ms (`$0.0000133/GB-s` + `$0.20/1M`) | $0.00001 | ₹0.001 |
| **Amazon Bedrock (Nova Lite)** | ~250 input + ~100 output tokens (skipped on `NONE` nights) | $0.00004 | ₹0.003 |
| **Amazon Polly (Kajal Neural)** | ~220 Hindi characters (`$16 / 1M` neural chars) | $0.00352 | ₹0.299 |
| **Amazon Transcribe (`hi-IN`)** | ~6 s voice reply (only when farmer speaks instead of tapping; `$0.024/min`) | $0.00240 | ₹0.204 |
| **DynamoDB (on-demand)** | ~6 writes + ~6 reads | $0.00001 | ₹0.001 |
| **S3 + EventBridge Scheduler** | Forecast cache + 1 OGG file + 2 scheduled triggers/day | < $0.00001 | < ₹0.001 |

**Total per farmer per night:**
- **Button reply:** **~$0.0038 (≈ ₹0.33 / night)**
- **Voice reply (with Transcribe, built but not demonstrated; blocked in our account):** **~$0.0062 (≈ ₹0.53 / night)**
- **No-frost (`NONE`) night:** **~$0.0002 (≈ ₹0.02 / night)** (skips Bedrock & Polly)

At ₹0.33–₹0.53 per farmer-night, protecting 1,000 farmers for an entire 30-night winter frost peak costs roughly **₹10,000–₹16,000 (~$120–$190)** — well within a $20 hackathon budget for a 5-farmer field run.
