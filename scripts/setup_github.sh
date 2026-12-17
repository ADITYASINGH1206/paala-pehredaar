#!/usr/bin/env bash
# One-time GitHub setup for paala-pehredaar.
# Run from the project folder on your Mac:  bash scripts/setup_github.sh
# Needs: gh (brew install gh) signed in as ADITYASINGH1206 (gh auth login), and jq (brew install jq).
set -euo pipefail
OWNER=ADITYASINGH1206
REPO=paala-pehredaar
cd "$(dirname "$0")/.."

command -v gh >/dev/null || { echo "Install gh: brew install gh && gh auth login"; exit 1; }
command -v jq >/dev/null || { echo "Install jq: brew install jq"; exit 1; }
gh auth status >/dev/null

# 1. CI workflow and PR template (written here because remote tools can't write .github)
mkdir -p .github/workflows
cat > .github/workflows/ci.yml <<'CI_EOF'
name: CI
on:
  pull_request:
  push:
    branches: [main]
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install ruff pytest
      - run: ruff check backend || true
      - run: if ls backend/tests/test_*.py >/dev/null 2>&1; then pytest -q backend/tests; else echo "no tests yet"; fi
  sam:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/setup-sam@v2
        with:
          use-installer: true
      - run: if [ -f infra/template.yaml ]; then sam validate --lint -t infra/template.yaml; else echo "no template yet"; fi
CI_EOF
cat > .github/pull_request_template.md <<'PR_EOF'
Closes #

## What changed

## How I tested it

## Shows up in the video?
- [ ] yes, shot: 
- [ ] no
PR_EOF
git add .github
git diff --cached --quiet || git commit -m "Add CI workflow and PR template"

# 2. Push to the private repo
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$OWNER/$REPO.git"
git push -u origin main

# 3. Invite collaborators (push access)
for u in sharadpolackalsunil AdityaRaj1304; do
  gh api -X PUT "repos/$OWNER/$REPO/collaborators/$u" -f permission=push >/dev/null && echo "Invited $u"
done

# 4. Labels
for l in infra aws backend data core ai security aws-oss observability docs submission integration field-run demo frontend; do
  gh label create "$l" -R "$OWNER/$REPO" --force >/dev/null
done

# 5. Issues from docs/issues.json (assignees work once invites are accepted;
#    until then GitHub may drop them, so re-run step 6 later)
jq -c '.[]' docs/issues.json | while read -r i; do
  title=$(jq -r .title <<<"$i")
  if gh issue list -R "$OWNER/$REPO" --state all --search "in:title \"$title\"" --json title -q '.[].title' | grep -Fxq "$title"; then
    echo "exists: $title"; continue
  fi
  body=$(jq -r '"**Goal:** \(.goal)\n\n**Tasks**\n" + ([.tasks[] | "- [ ] " + .] | join("\n")) + "\n\n**Done when:** \(.done)\n\n**Day:** \(.day) · Plan: docs/PLAN.md · Design: docs/ARCHITECTURE.md"' <<<"$i")
  labels=$(jq -r '.labels | join(",")' <<<"$i")
  gh issue create -R "$OWNER/$REPO" --title "$title" --body "$body" --label "$labels" >/dev/null && echo "created: $title"
done

# 6. Assign owners (safe to re-run after teammates accept the invite)
bash scripts/assign_issues.sh
