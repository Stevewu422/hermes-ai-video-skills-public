#!/usr/bin/env bash
set -euo pipefail

TEXT="${1:-你好，主人。这个是 Hermes Qwen TTS 一键测试。}"
OUT="${2:-/tmp/hermes_qwen_tts_smoketest.wav}"

cd /root/.hermes/hermes-agent
set -a
source /root/.hermes/.env
set +a
source venv/bin/activate

export HERMES_SESSION_PLATFORM=telegram

echo "[qwen-tts-smoketest] text: $TEXT"
echo "[qwen-tts-smoketest] output: $OUT"

python - <<'PY' "$TEXT" "$OUT"
import json
import sys
from pathlib import Path
from tools.tts_tool import text_to_speech_tool

text = sys.argv[1]
out = Path(sys.argv[2])
out.parent.mkdir(parents=True, exist_ok=True)
if out.exists():
    out.unlink()

result = json.loads(text_to_speech_tool(text, output_path=str(out)))
print(json.dumps(result, ensure_ascii=False))
print(f"EXISTS={out.exists()} SIZE={out.stat().st_size if out.exists() else 0}")
PY
