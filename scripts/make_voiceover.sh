#!/usr/bin/env bash
# Makes the demo-video voice-over with Amazon Polly (voice Kajal), one mp3 per scene.
#   AWS_PROFILE=paala bash scripts/make_voiceover.sh
# Output: video-work/vo/*.mp3 (git-ignored) and the length of each, so the scenes can be timed.
set -euo pipefail
cd "$(dirname "$0")/.."
export AWS_PROFILE="${AWS_PROFILE:-paala}" AWS_REGION="${AWS_REGION:-ap-southeast-2}" AWS_DEFAULT_REGION="${AWS_REGION:-ap-southeast-2}"
OUT=video-work/vo; mkdir -p "$OUT"
say_it() { # say_it <name> <language> <text>
  aws polly synthesize-speech --engine neural --voice-id Kajal --language-code "$2" \
    --output-format mp3 --text "$3" "$OUT/$1.mp3" >/dev/null
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/$1.mp3" 2>/dev/null || echo "?")
  printf '%-16s %6.1fs\n' "$1" "$dur" 2>/dev/null || echo "$1 $dur"
}
# English narration: blocks that start with "## <name> (...)" in video/narration.txt
awk '/^## /{name=$2; next} NF{print name "\t" $0}' video/narration.txt | while IFS=$'\t' read -r name text; do
  say_it "$name" en-IN "$text"
done
say_it hindi_voice_note hi-IN "$(cat video/hindi_voice_note.txt)"
echo "Done. Files are in $OUT"
