# Telegram 交付与 custom voice 修订实战记录

## 背景
一次 8 段 Jimeng/Seedance + Qwen TTS 短视频任务中，成片约 80 秒、1088×1920、55.9MB。用户要求“直接发到聊天里面来看”，原片用 Telegram media 直发失败：

- warning: `Request Entity Too Large`

## 复用结论

### 1. 交付前同时准备“原片”和“Telegram 预览版”
- 保留原片：1088×1920，高码率，用于发布/归档。
- 另导出 Telegram 预览版：720×1280、CRF 27、音频 96k，目标控制在约 10MB 级别，适合聊天内直接预览。

推荐命令：
```bash
ffmpeg -y -i final.mp4 \
  -c:v libx264 -preset medium -crf 27 \
  -vf 'scale=720:1280' \
  -c:a aac -b:a 96k \
  final_tg.mp4
```

验证：
```bash
stat -c '%s' final_tg.mp4
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height -of json final_tg.mp4
```

### 2. 如果 Telegram 原片直发失败，不要反复重发同一个大文件
正确顺序：
1. 读 warning / error，确认是否为 `Request Entity Too Large`。
2. 立即压缩预览版。
3. 用 `MEDIA:/abs/path/final_tg.mp4` 发送到聊天。
4. 明确说明原片路径仍保留，可另走直链/网盘/平台发布。

### 3. 用户要求“customed 我自己的声音”时的最稳流程
先列已有 Qwen clone voice：
```bash
set -a && source /root/.hermes/.env && set +a
python3 - <<'PY'
import os, requests
url='https://dashscope-intl.aliyuncs.com/api/v1/services/audio/tts/customization'
headers={'Authorization':f"Bearer {os.getenv('DASHSCOPE_API_KEY','')}",'Content-Type':'application/json'}
payload={'model':'qwen-voice-enrollment','input':{'action':'list'}}
r=requests.post(url,headers=headers,json=payload,timeout=120)
print(r.status_code)
print(r.text)
PY
```

本次可用 clone 示例：
- `voice`: `qwen-tts-vc-stevetest-voice-20260415031920138-7089`
- `target_model`: `qwen3-tts-vc-2026-01-22`

合成 payload 用 clone 模型，不要只靠 instructions 改风格：
```json
{
  "model": "qwen3-tts-vc-2026-01-22",
  "input": {
    "text": "旁白文本",
    "voice": "qwen-tts-vc-stevetest-voice-20260415031920138-7089",
    "language_type": "Chinese"
  }
}
```

### 4. 修订已有多段视频时，尽量复用合格资产
如果用户只要求：
- 第 1 段重新做竖屏构图
- 第 2-8 段换成 custom voice

不要重跑全部视频。正确做法：
1. 第 1 段单独重新生成 silent clip，prompt 明确写 `Strict vertical smartphone video composition`、`no horizontal letterboxing`、`subjects centered in vertical safe area`。
2. 第 2-8 段复用已通过 ffprobe 的 silent clips。
3. 只重生第 2-8 段 clone voice 音频并重新合成。
4. 最后重新 concat、烧字幕、导出原片和 Telegram 预览版。

### 5. 下载 Jimeng MP4 要做完整性重试
曾出现：
- `http.client.IncompleteRead`

修复方式：下载到 `.part`，失败重试；成功后 `ffprobe` 校验有 video stream 且时长 > 4 秒，再替换正式文件。不要只按文件大小判断成功。
