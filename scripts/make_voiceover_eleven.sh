#!/usr/bin/env bash
# Makes the demo-video voice-over with ElevenLabs (eleven_v3, expressive), one mp3 per scene.
#   ELEVEN_API_KEY=sk_... VOICE_NAME="Brian" bash scripts/make_voiceover_eleven.sh
#   (or VOICE_ID=<id> instead of VOICE_NAME)
# Reads video/narration_expressive.txt ([tags] steer the delivery and are not spoken).
# Optional: STABILITY=0.0 (more expressive) | 0.5 (natural, default) | 1.0 (steady)
# Output: video-work/vo_male/*.mp3 (git-ignored) and the length of each.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ELEVEN_API_KEY:?set ELEVEN_API_KEY (ElevenLabs > Profile > API keys)}"
STABILITY="${STABILITY:-0.5}"
OUT=video-work/vo_male; mkdir -p "$OUT"
API=https://api.elevenlabs.io

if [ -z "${VOICE_ID:-}" ]; then
  : "${VOICE_NAME:?set VOICE_NAME (as shown in ElevenLabs) or VOICE_ID}"
  VOICE_ID=$(curl -sf "$API/v1/voices" -H "xi-api-key: $ELEVEN_API_KEY" | python3 -c '
import json,sys
name=sys.argv[1].lower()
vs=json.load(sys.stdin)["voices"]
m=[v for v in vs if v["name"].lower()==name] or [v for v in vs if v["name"].lower().startswith(name)]
print(m[0]["voice_id"] if m else "")' "$VOICE_NAME")
  [ -n "$VOICE_ID" ] || { echo "Voice '$VOICE_NAME' not in your voices. Add it from the Voice Library first, or pass VOICE_ID."; exit 1; }
fi
echo "Voice id: $VOICE_ID  (stability $STABILITY)"

# Spoken spellings so the voice says the Hindi names well (subtitles keep the real spelling)
speakable() { sed -e 's/Paala Pehredaar/Paala Peh-reh-daar/g' -e 's/Hisar/Hissar/g'; }

awk '/^#/ && !/^## /{next} /^## /{name=$2; next} NF{print name "\t" $0}' video/narration_expressive.txt |
while IFS=$'\t' read -r name text; do
  body=$(printf '%s' "$text" | speakable | python3 -c '
import json,sys
print(json.dumps({"text":sys.stdin.read().strip(),"model_id":"eleven_v3",
  "voice_settings":{"stability":float(sys.argv[1]),"similarity_boost":0.75}}))' "$STABILITY")
  code=$(curl -s -o "$OUT/$name.mp3" -w '%{http_code}' \
    "$API/v1/text-to-speech/$VOICE_ID?output_format=mp3_44100_128" \
    -H "xi-api-key: $ELEVEN_API_KEY" -H 'Content-Type: application/json' -d "$body")
  if [ "$code" != 200 ]; then echo "$name failed (HTTP $code): $(head -c 300 "$OUT/$name.mp3")"; rm -f "$OUT/$name.mp3"; exit 1; fi
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/$name.mp3" 2>/dev/null || echo "?")
  echo "$name  ${dur}s"
done
echo "Done. Files are in $OUT"
