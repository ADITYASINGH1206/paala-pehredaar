#!/usr/bin/env bash
# Assign each issue to its owner from docs/issues.json (40% / 40% / 20%).
# Re-run after Sharad and Aditya Raj accept their invitations.
set -euo pipefail
OWNER=ADITYASINGH1206; REPO=paala-pehredaar
cd "$(dirname "$0")/.."
jq -c '.[]' docs/issues.json | while read -r i; do
  title=$(jq -r .title <<<"$i"); who=$(jq -r .a <<<"$i")
  num=$(gh issue list -R "$OWNER/$REPO" --state all --search "in:title \"$title\"" --json number,title -q ".[] | select(.title==\"$title\") | .number" | head -1)
  [ -n "$num" ] || { echo "missing: $title"; continue; }
  gh issue edit "$num" -R "$OWNER/$REPO" --add-assignee "$who" >/dev/null 2>&1 && echo "#$num -> $who" || echo "#$num: $who has not accepted the invite yet"
done
