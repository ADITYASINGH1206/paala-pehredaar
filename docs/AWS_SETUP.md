# AWS setup — step by step

Do these in order. One person (Aditya K S) owns the account; Sharad and Aditya Raj get IAM Identity Center users. Region everywhere: **ap-southeast-2 (Sydney)**.

## 0. Account (15 min)
1. Sign in to the AWS account that has the hackathon's $200 credits. If credits run low, use the organisers' request form: https://www.wemakedevs.org/forms/winter-hacks-credits-request
2. **Billing → Budgets → Create budget**: monthly cost budget, $20, email alerts at 50% / 80% / 100% to all three of us.
3. Enable **MFA** on the root user. Never use root after this.

## 1. Team access (15 min)
1. **IAM Identity Center** → enable in `ap-southeast-2`.
2. Create users: `aditya-ks`, `sharad`, `aditya-raj`.
3. Permission set `PowerUserAccess` + inline `iam:PassRole`, `iam:CreateRole`, `iam:AttachRolePolicy`, `iam:PutRolePolicy` scoped to `arn:aws:iam::*:role/paala-*` (SAM creates roles).
4. Each person: `aws configure sso --profile paala`, then `aws sso login --profile paala`.

## 2. Local tools (each person, 10 min)
```bash
brew install awscli aws-sam-cli python@3.12 node
sam --version          # ≥ 1.120
aws --version
```

## 3. Bedrock model access (do first — it can take time)
1. **Bedrock → Model access** in `ap-southeast-2` → request **Amazon Nova Lite** (and Nova Micro as backup).
2. If Nova Lite isn't served in Mumbai, use the cross-region inference profile `apac.amazon.nova-lite-v1:0`. Our Env submission hit exactly this confusion; the profile ID is what goes in `BedrockModelId`.
3. **Bedrock → Guardrails → Create**: name `paala-guardrail`; deny topics (medical, politics, finance); profanity filter on; contextual grounding on. Note the guardrail ID and version.
4. Smoke test:
```bash
aws bedrock-runtime converse --profile paala --region ap-southeast-2 \
  --model-id apac.amazon.nova-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"नमस्ते"}]}]'
```
Fallback if access is delayed: the template text path still works; label it in the video.

## 4. Secrets (SSM Parameter Store)
```bash
aws ssm put-parameter --profile paala --name /paala/telegram/token        --type SecureString --value '<from BotFather>'
aws ssm put-parameter --profile paala --name /paala/telegram/webhook-secret --type SecureString --value "$(openssl rand -hex 24)"
```

## 5. Deploy the backend (SAM)
```bash
cd infra
sam build
sam deploy --guided --profile paala   # first time; writes samconfig.toml
# later:
sam deploy --profile paala --no-fail-on-empty-changeset
```
`--no-fail-on-empty-changeset` avoids the "No changes to deploy" error that broke our scripts last time.

Stack outputs to note: `ApiUrl`, `StateMachineArn`, `UserPoolId`, `UserPoolClientId`, `AudioBucket`, `PlaceIndexName`, `MapName`.

## 6. Telegram webhook
```bash
TOKEN=$(aws ssm get-parameter --profile paala --name /paala/telegram/token --with-decryption -q Parameter.Value --output text)
SECRET=$(aws ssm get-parameter --profile paala --name /paala/telegram/webhook-secret --with-decryption -q Parameter.Value --output text)
curl "https://api.telegram.org/bot$TOKEN/setWebhook" \
  -d url="<ApiUrl>/telegram" -d secret_token="$SECRET" -d drop_pending_updates=true
```

## 7. Polly and Transcribe
- Polly: no setup; uses voice `Kajal` (neural) with `LanguageCode=hi-IN`. Check it in the console once.
- Transcribe: no setup; batch jobs with `LanguageCode=hi-IN` on the OGG voice note copied to S3 (Telegram sends OGG/Opus, which Transcribe accepts).

## 8. Amazon Location
Created by the SAM template: a map (`paala-map`, style `VectorEsriNavigation` or HERE Explore) and a place index (`paala-places`, data source Esri/HERE). The web app reads them with a Cognito identity pool's unauthenticated role or an API key created in the template.

## 9. Cognito
Created by SAM: user pool `paala-volunteers`, app client without secret, groups `volunteer` and `admin`. Create demo users:
```bash
aws cognito-idp admin-create-user --profile paala --user-pool-id <UserPoolId> --username kvk-hisar --temporary-password '<temporary-password>'
```

## 10. Amplify Hosting (web app)
1. **Amplify → New app → Host web app → GitHub** → `ADITYASINGH1206/paala-pehredaar`, branch `main`, app root `frontend`.
2. Build settings come from `frontend/amplify.yml`.
3. Environment variables: `VITE_API_URL`, `VITE_USER_POOL_ID`, `VITE_USER_POOL_CLIENT_ID`, `VITE_MAP_NAME`, `VITE_REGION=ap-southeast-2`.
4. New accounts can't always create CloudFront distributions while under verification; Amplify Hosting is our path either way.

## 11. Observability
- Powertools in every Lambda: `Logger`, `Tracer`, `Metrics` (namespace `PaalaPehredaar`).
- SAM template creates a CloudWatch dashboard `paala-night` and alarms on Lambda errors, Step Functions failed executions and escalations > 5/night.
- X-Ray tracing enabled on Lambdas and the state machine.

## 12. Cost (fill in on Sun)
Record in README: cost per farmer per night = Lambda + Step Functions transitions + Polly characters + Bedrock tokens + Transcribe seconds + DynamoDB writes. Expected: well under ₹1 per farmer per night.

## 13. Cleanup after judging
`sam delete --profile paala`, delete the Amplify app, empty and delete buckets, revoke the Telegram webhook.
