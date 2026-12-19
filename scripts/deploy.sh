#!/usr/bin/env bash
# One-command deploy for Paala Pehredaar. Run it on your own machine:
#
#   bash scripts/deploy.sh                 # dev stack, schedules off
#   STAGE=demo bash scripts/deploy.sh      # demo stack, 17:30 / 07:00 schedules on
#
# Safe to re-run: every step reuses what already exists.
# Your AWS keys and Telegram token stay on this machine. The script prints a short
# summary at the end, with no secrets in it, that you can paste back to Claude.
set -euo pipefail

PROFILE="${PROFILE:-paala}"
REGION="${REGION:-ap-southeast-2}"
STAGE="${STAGE:-dev}"
STACK="paala-pehredaar-${STAGE}"
CONFIG_ENV=$([ "$STAGE" = "demo" ] && echo demo || echo default)
SCHEDULES=$([ "$STAGE" = "demo" ] && echo ENABLED || echo DISABLED)
GUARDRAIL_NAME="paala-guardrail"
DEMO_VOLUNTEER="${DEMO_VOLUNTEER:-kvk-hisar}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AWS=(aws --profile "$PROFILE" --region "$REGION")

step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
ok() { printf '    \033[32mok\033[0m %s\n' "$*"; }
warn() { printf '    \033[33m!!\033[0m %s\n' "$*"; }
die() { printf '\033[31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }

step "1/9 Checking tools and AWS sign-in (profile=$PROFILE, region=$REGION, stage=$STAGE)"
for t in aws sam python3 jq curl; do command -v "$t" >/dev/null || die "$t is not installed (see docs/DEPLOY_ACCESS.md)"; done
ACCOUNT=$("${AWS[@]}" sts get-caller-identity --query Account --output text 2>/dev/null) \
  || die "AWS profile '$PROFILE' is not signed in. Run: aws sso login --profile $PROFILE  (or aws configure --profile $PROFILE)"
ok "account $ACCOUNT"

step "2/9 Bedrock: checking Nova Lite access"
BEDROCK_OK=false
if "${AWS[@]}" bedrock-runtime converse --model-id apac.amazon.nova-lite-v1:0 \
  --messages '[{"role":"user","content":[{"text":"Say OK"}]}]' \
  --inference-config '{"maxTokens":5}' >/dev/null 2>&1; then
  BEDROCK_OK=true; ok "Nova Lite answers"
else
  warn "Nova Lite did not answer. Request model access in the Bedrock console (Model access -> Amazon Nova Lite)."
  warn "Deploy continues: messages use the plain Hindi template until access is granted."
fi

step "3/9 Bedrock Guardrail ($GUARDRAIL_NAME)"
GUARDRAIL_ID=$("${AWS[@]}" bedrock list-guardrails --query "guardrails[?name=='$GUARDRAIL_NAME'].id | [0]" --output text 2>/dev/null || true)
if [ -z "$GUARDRAIL_ID" ] || [ "$GUARDRAIL_ID" = "None" ]; then
  GUARDRAIL_ID=$("${AWS[@]}" bedrock create-guardrail --name "$GUARDRAIL_NAME" \
    --description "Paala Pehredaar: farm advice wording only" \
    --blocked-input-messaging "माफ़ कीजिए, यह संदेश नहीं भेजा जा सकता।" \
    --blocked-outputs-messaging "माफ़ कीजिए, यह संदेश नहीं भेजा जा सकता।" \
    --topic-policy-config '{"topicsConfig":[
      {"name":"Medical","definition":"Medical, medicine or health advice for people or animals.","type":"DENY"},
      {"name":"Finance","definition":"Loans, investments, prices or financial advice.","type":"DENY"},
      {"name":"Politics","definition":"Politics, elections, parties or government schemes.","type":"DENY"}]}' \
    --content-policy-config '{"filtersConfig":[
      {"type":"HATE","inputStrength":"HIGH","outputStrength":"HIGH"},
      {"type":"INSULTS","inputStrength":"HIGH","outputStrength":"HIGH"},
      {"type":"VIOLENCE","inputStrength":"HIGH","outputStrength":"HIGH"},
      {"type":"MISCONDUCT","inputStrength":"HIGH","outputStrength":"HIGH"}]}' \
    --query guardrailId --output text 2>/dev/null || true)
  [ -n "$GUARDRAIL_ID" ] && [ "$GUARDRAIL_ID" != "None" ] && ok "created $GUARDRAIL_ID" \
    || { warn "could not create the Guardrail (needs bedrock:CreateGuardrail); deploying without it"; GUARDRAIL_ID=""; }
else
  ok "reusing $GUARDRAIL_ID"
fi

step "4/9 Secrets in SSM Parameter Store"
if ! "${AWS[@]}" ssm get-parameter --name /paala/telegram/token >/dev/null 2>&1; then
  if [ -z "${TELEGRAM_TOKEN:-}" ]; then
    printf '    Paste the bot token from @BotFather (input hidden): '
    read -rs TELEGRAM_TOKEN; echo
  fi
  [ -n "$TELEGRAM_TOKEN" ] || die "no Telegram token given"
  "${AWS[@]}" ssm put-parameter --name /paala/telegram/token --type SecureString --value "$TELEGRAM_TOKEN" >/dev/null
  ok "saved /paala/telegram/token"
else
  ok "/paala/telegram/token already set"
fi
if ! "${AWS[@]}" ssm get-parameter --name /paala/telegram/webhook-secret >/dev/null 2>&1; then
  "${AWS[@]}" ssm put-parameter --name /paala/telegram/webhook-secret --type SecureString \
    --value "$(openssl rand -hex 24)" >/dev/null
  ok "generated /paala/telegram/webhook-secret"
else
  ok "/paala/telegram/webhook-secret already set"
fi

step "5/9 sam build + sam deploy ($STACK)"
cd "$ROOT/infra"
sam build
sam deploy --config-env "$CONFIG_ENV" --profile "$PROFILE" --region "$REGION" \
  --no-fail-on-empty-changeset \
  --parameter-overrides "Stage=$STAGE" "ScheduleState=$SCHEDULES" \
    "GuardrailId=$GUARDRAIL_ID" "GuardrailVersion=DRAFT"
cd "$ROOT"

out() {
  "${AWS[@]}" cloudformation describe-stacks --stack-name "$STACK" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}
API_URL=$(out ApiUrl); POOL_ID=$(out UserPoolId); CLIENT_ID=$(out UserPoolClientId)
MAP_NAME=$(out MapName); PLACE_INDEX=$(out PlaceIndexName); KEY_NAME=$(out LocationApiKeyName)
LOCATION_KEY=$("${AWS[@]}" location describe-key --key-name "$KEY_NAME" --query Key --output text)
ok "API $API_URL"

step "6/9 Writing frontend/.env.local (git-ignored)"
cat > "$ROOT/frontend/.env.local" <<EOF
VITE_API_URL=$API_URL
VITE_REGION=$REGION
VITE_USER_POOL_ID=$POOL_ID
VITE_USER_POOL_CLIENT_ID=$CLIENT_ID
VITE_MAP_NAME=$MAP_NAME
VITE_PLACE_INDEX_NAME=$PLACE_INDEX
VITE_LOCATION_API_KEY=$LOCATION_KEY
EOF
ok "restart 'npm run dev' to pick it up; use the same values in Amplify's environment variables"

step "7/9 Seeding villages and demo farmers"
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || PY=python3
"$PY" "$ROOT/scripts/seed.py" --stage "$STAGE" --profile "$PROFILE" && ok "seeded"

step "8/9 Demo KVK volunteer ($DEMO_VOLUNTEER)"
if "${AWS[@]}" cognito-idp admin-get-user --user-pool-id "$POOL_ID" --username "$DEMO_VOLUNTEER" >/dev/null 2>&1; then
  ok "already exists"
else
  TEMP_PW="Paala-$(openssl rand -hex 4)A1"
  "${AWS[@]}" cognito-idp admin-create-user --user-pool-id "$POOL_ID" --username "$DEMO_VOLUNTEER" \
    --temporary-password "$TEMP_PW" --message-action SUPPRESS \
    --user-attributes Name=custom:villageId,Value="${DEMO_VOLUNTEER#kvk-}" >/dev/null
  "${AWS[@]}" cognito-idp admin-add-user-to-group --user-pool-id "$POOL_ID" \
    --username "$DEMO_VOLUNTEER" --group-name volunteer
  ok "created; temporary password: $TEMP_PW (you set a new one at first sign-in)"
fi

step "9/9 Telegram webhook + health check"
TOKEN=$("${AWS[@]}" ssm get-parameter --name /paala/telegram/token --with-decryption --query Parameter.Value --output text)
SECRET=$("${AWS[@]}" ssm get-parameter --name /paala/telegram/webhook-secret --with-decryption --query Parameter.Value --output text)
HOOK=$(curl -s "https://api.telegram.org/bot$TOKEN/setWebhook" -d url="$API_URL/telegram" \
  -d secret_token="$SECRET" -d drop_pending_updates=true | jq -r '.ok')
menu() { # menu <language-code or empty> ; prints the JSON body for setMyCommands
  (cd "$ROOT/backend/src" && "$PY" -c "import json,sys; from telegram.i18n import bot_commands; l=sys.argv[1]; b={'commands': bot_commands(l or 'hi')}; b.update({'language_code': l} if l else {}); print(json.dumps(b, ensure_ascii=False))" "$1" 2>/dev/null || true)
}
MENU_OK=1
for L in "" en; do
  BODY=$(menu "$L")
  [ -n "$BODY" ] && curl -s "https://api.telegram.org/bot$TOKEN/setMyCommands" -H 'Content-Type: application/json' \
    -d "$BODY" | jq -e '.ok' >/dev/null || MENU_OK=0
done
[ "$MENU_OK" = 1 ] && ok "bot menu set in Hindi and English (/aaj /madad /invite /lang /stop /start)" \
  || warn "setMyCommands failed"
unset TOKEN SECRET
[ "$HOOK" = "true" ] && ok "webhook set to $API_URL/telegram" || warn "setWebhook failed; check the bot token"
HEALTH=$(curl -s "$API_URL/health" || true)
VILLAGES=$(curl -s "$API_URL/villages" | jq '.villages | length' 2>/dev/null || echo "?")

cat <<EOF

================ Paste this back to Claude (no secrets) ================
stack:      $STACK  (account $ACCOUNT, $REGION)
api:        $API_URL
health:     $HEALTH
villages:   $VILLAGES
bedrock:    $BEDROCK_OK   guardrail: ${GUARDRAIL_ID:-none}
cognito:    $POOL_ID / $CLIENT_ID   volunteer: $DEMO_VOLUNTEER
location:   $MAP_NAME, $PLACE_INDEX (key in frontend/.env.local)
telegram:   webhook=$HOOK
schedules:  $SCHEDULES
=========================================================================
Next: open Telegram, send /start to your bot, then:
  python3 scripts/run_now.py --stage $STAGE --profile $PROFILE --timeout 120
EOF
