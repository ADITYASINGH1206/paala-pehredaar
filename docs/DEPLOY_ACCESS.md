# Deploying, and how to give Claude access

There are two ways to deploy. **Path A is recommended:** you run one script, and your keys never leave your Mac. Path B lets Claude run it, but it needs a network setting changed first.

Why it works this way: Claude's workspace, and the sandboxed shell it uses on your Mac, cannot reach `*.amazonaws.com` (requests come back with `request blocked: no rule allows host`). Claude can write and test all the code, but someone with network access to AWS has to run `sam deploy`.

---

## Before either path (about 20 minutes, once)

1. **AWS account and region.** Sign in to the account with the hackathon credits. Every step uses `ap-southeast-2` (Mumbai).
2. **Budget alarm.** Billing → Budgets → Create budget: monthly cost, $20, email at 50%, 80% and 100%.
3. **Bedrock model access.** Bedrock console → Model access → request **Amazon Nova Lite**. This can take a while, so do it first. Until it's granted, the app sends the plain Hindi template instead of the reworded message, and still works.
4. **Telegram bot.** In Telegram, message **@BotFather** → `/newbot` → name it (e.g. "Paala Pehredaar"). Copy the token it gives you. Don't paste it into chat; the script asks for it with hidden input.
5. **Tools on your Mac:**
   ```bash
   brew install awscli aws-sam-cli jq python@3.12 node
   pip3 install boto3
   ```
6. **An AWS profile called `paala`.** Use either option:
   - IAM Identity Center (best): `aws configure sso --profile paala`, then `aws sso login --profile paala`
   - An IAM user's access key: `aws configure --profile paala` (region `ap-southeast-2`, output `json`)

   The identity needs permission to create everything in `infra/template.yaml`. For a hackathon account, `AdministratorAccess` on a dedicated user or role is simplest. Remove it after judging.

---

## Path A (recommended): you run the script

```bash
cd ~/Documents/Hackathons/"AWS Winter hacks"
git pull
bash scripts/deploy.sh                 # dev stack, schedules off
# later, for the field run and the video:
STAGE=demo bash scripts/deploy.sh      # schedules on at 17:30 and 07:00 IST
```

What it does, in order (safe to re-run):

| Step | What happens |
|---|---|
| 1 | Checks the tools and that profile `paala` is signed in |
| 2 | Checks Bedrock Nova Lite answers (warns if access isn't granted yet) |
| 3 | Creates the Bedrock Guardrail `paala-guardrail`, or reuses it |
| 4 | Saves the Telegram token (asked once, hidden) and a random webhook secret to SSM Parameter Store |
| 5 | `sam build` and `sam deploy` for the whole stack |
| 6 | Writes `frontend/.env.local` with the API URL, Cognito IDs and Amazon Location key (git-ignored) |
| 7 | Seeds the 6 Hisar villages and 3 demo farmers |
| 8 | Creates the demo KVK volunteer `kvk-hisar` in Cognito and prints a temporary password |
| 9 | Points the Telegram webhook at the API and runs a health check |

At the end it prints a block marked **"Paste this back to Claude"**. It contains no secrets, so send it as it is. Then restart `npm run dev`, and the app switches from preview data to live data.

---

## Path B: Claude runs the deploy

Only use this if you want Claude to run the commands.

1. **Let the workspace reach AWS.** In claude.ai, open Settings → Capabilities and add `amazonaws.com` to the allowed domains. On a Team or Enterprise plan, your admin does this under Organization settings → Capabilities.
2. **Give Claude short-lived credentials.** Don't hand over a long-lived access key. Create a session that expires on its own:
   ```bash
   aws sso login --profile paala
   aws configure export-credentials --profile paala --format env > .aws-session.env
   ```
   This writes `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` and an expiry, usually 1 to 12 hours. `.aws-session.env` is git-ignored.
3. **Hand over the file, not the text.** Leave `.aws-session.env` in the project folder and tell Claude it's there. Claude copies it into its workspace and deletes it there when done. Don't paste keys into chat, because chat history keeps them.
4. **Telegram token.** Either run step 4 of Path A yourself (`bash scripts/deploy.sh` stops at the prompt; Ctrl-C after it saves), or save it directly:
   ```bash
   aws ssm put-parameter --profile paala --region ap-southeast-2 \
     --name /paala/telegram/token --type SecureString --value '<token>'
   ```
5. When the session expires, Claude loses access by itself. If you used a long-lived key instead, rotate it after the event.

---

## Hosting the web app (Amplify, about 10 minutes)

1. Amplify console → **Create new app** → GitHub → `ADITYASINGH1206/paala-pehredaar`, branch `main`. It detects `frontend/amplify.yml` (build settings and the rewrite rule for `/app/...` pages are already in it).
2. **Environment variables:** copy the seven `VITE_*` lines from `frontend/.env.local`.
3. Deploy, then open the `amplifyapp.com` URL in a signed-out window. This is the live URL for the README and the submission.

---

## After the deploy: quick checks

```bash
curl "$(grep VITE_API_URL frontend/.env.local | cut -d= -f2)/health"    # {"ok": true, ...}
python3 scripts/run_now.py --stage dev --profile paala --timeout 120      # one evening run, 2-minute wait
```

- **Telegram:** send `/start` to the bot and finish onboarding. Then run `run_now.py`; the voice note and buttons should arrive.
- **Voice reply:** hold the mic and say "मैंने पानी लगा दिया". You should see the Transcribe job in the console, and the execution continue.
- **Console:** at `/app/console`, sign in as `kvk-hisar` with the temporary password and set a new one.
- **Step Functions console:** the execution graph should be paused on `SendAndWait`. That's the key shot for the video.

## Cleanup after judging

```bash
sam delete --stack-name paala-pehredaar-dev --profile paala --region ap-southeast-2
```
Also delete the Amplify app, the Guardrail and the SSM parameters, and remove the Telegram webhook (`https://api.telegram.org/bot<token>/deleteWebhook`).
