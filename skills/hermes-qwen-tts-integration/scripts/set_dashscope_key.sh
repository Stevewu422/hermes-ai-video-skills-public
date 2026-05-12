#!/usr/bin/env bash
set -euo pipefail

ENV_FILE="${HOME}/.hermes/.env"
BACKUP_SUFFIX="$(date +%Y%m%d-%H%M%S)"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "[set-dashscope-key] .env not found: $ENV_FILE" >&2
  exit 1
fi

read -r -s -p "Enter new DASHSCOPE_API_KEY: " NEW_KEY
echo

if [[ -z "$NEW_KEY" ]]; then
  echo "[set-dashscope-key] Empty key, abort." >&2
  exit 1
fi

cp "$ENV_FILE" "$ENV_FILE.bak.$BACKUP_SUFFIX"
echo "[set-dashscope-key] Backup: $ENV_FILE.bak.$BACKUP_SUFFIX"

export NEW_KEY
python3 - <<'PY'
from pathlib import Path
import os, re
p = Path.home() / '.hermes' / '.env'
text = p.read_text()
key_line = f"DASHSCOPE_API_KEY={os.environ['NEW_KEY']}\n"
if 'DASHSCOPE_API_KEY=' in text:
    text = re.sub(r'(?m)^DASHSCOPE_API_KEY=.*\n?', key_line, text)
else:
    text = text.rstrip('\n') + '\n\n# DashScope / Qwen API Key (Alibaba Cloud Model Studio)\n' + key_line
p.write_text(text)
print(f"[set-dashscope-key] Updated {p}")
PY

echo "[set-dashscope-key] Done. Now run the smoketest script to verify."
