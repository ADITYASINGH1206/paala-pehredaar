#!/usr/bin/env bash
# Makes the demo-video voice-over with Amazon Polly, one mp3 per scene.
#   AWS_PROFILE=paala bash scripts/make_voiceover.sh
# Default voice: Matthew (generative engine, us-east-1). If that is not allowed in the account,
# it falls back to Matthew on the neural engine in ap-southeast-2.
# Output: video-work/vo_male/*.mp3 (git-ignored) and the length of each.
set -euo pipefail
cd "$(dirname "$0")/.."
export AWS_PROFILE="${AWS_PROFILE:-paala}"
VOICE="${VOICE:-Matthew}"
OUT=video-work/vo_male; mkdir -p "$OUT"

# Spoken spellings so an English voice says the Hindi names well (subtitles keep the real spelling)
speakable() { sed -e 's/Paala Pehredaar/Paala Peh-reh-daar/g' -e 's/Hisar/Hissar/g'; }

say_it() { # say_it <name> <text>
  if ! aws polly synthesize-speech --region us-east-1 --engine generative --voice-id "$VOICE" \
        --output-format mp3 --sample-rate 24000 --text "$2" "$OUT/$1.mp3" >/dev/null 2>"$OUT/.err"; then
    echo "  generative engine refused ($(head -c 160 "$OUT/.err")), using neural in ap-southeast-2"
    aws polly synthesize-speech --region ap-southeast-2 --engine neural --voice-id "$VOICE" \
        --output-format mp3 --text "$2" "$OUT/$1.mp3" >/dev/null
  fi
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/$1.mp3" 2>/dev/null || echo "?")
  echo "$1  ${dur}s"
}

awk '/^## /{name=$2; next} NF{print name "\t" $0}' video/narration.txt | while IFS=$'\t' read -r name text; do
  say_it "$name" "$(printf '%s' "$text" | speakable)"
done
rm -f "$OUT/.err"
echo "Done. Files are in $OUT"
