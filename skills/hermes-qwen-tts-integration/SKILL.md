---
name: hermes-qwen-tts-integration
description: 在 Hermes 中接入并验证阿里云 DashScope Qwen-TTS，并打通 Telegram voice bubble 的安全全链路流程。
tags: [tts, qwen, dashscope, hermes, voice, alibaba-cloud]
version: 1.0
author: Hermes Agent
---

# Hermes 接入 Qwen-TTS（Telegram voice bubble 全链路，默认 provider 可保持不切换）

## Umbrella consolidation notes

This is the class-level umbrella for Hermes Qwen/DashScope TTS and voice cloning. It absorbs narrower session skills for:

- minimal provider integration and smoke testing;
- setting an existing Qwen clone voice as Hermes default or Telegram override;
- voice candidate probing, sample generation, and male/female clone selection;
- Telegram voice-bubble verification and original voice-message path injection.

Keep one-off API discoveries, exact responses, and migration logs in `references/`; keep reusable probes in `scripts/`.

## 何时使用
适用于以下场景：
- 需要把阿里云 DashScope 的 Qwen-TTS 接入 Hermes
- 想让 `text_to_speech` 支持 `qwen` provider
- 但暂时不希望把默认 `tts.provider` 从 `edge` 切走
- 需要真实联调新加坡区域 Qwen-TTS 接口

## 结论
最稳妥做法是：
1. 先在 `tools/tts_tool.py` 新增 `qwen` provider
2. 在 `~/.hermes/config.yaml` 预埋 `tts.qwen` 配置
3. 保持 `tts.provider: edge`
4. 通过 `tts.platform_overrides.telegram.provider: qwen` 让 Telegram 单独走 qwen
5. 安装 `ffmpeg`，把 qwen 输出转成 `.ogg`，让 Telegram 发送 voice bubble
6. 用临时 patch/mock 或 smoketest 脚本做真实联调
7. 成功后再决定是否切默认 provider

## 关键路径
- TTS 主实现：`tools/tts_tool.py`
- 用户配置：`~/.hermes/config.yaml`
- 密钥文件：`~/.hermes/.env`
- TTS 测试：`tests/tools/test_tts_qwen.py`
- Skill 内 smoketest 脚本：`scripts/qwen_tts_smoketest.sh`
- Skill 内安全写 key 脚本：`scripts/set_dashscope_key.sh`

## 配置要求
### config.yaml
确保存在：

```yaml
tts:
  provider: edge
  edge:
    voice: zh-CN-XiaoxiaoNeural
  qwen:
    model: qwen3-tts-flash
    voice: Cherry
    format: wav
    base_url: https://dashscope-intl.aliyuncs.com/api/v1
    language_type: Chinese
  platform_overrides:
    telegram:
      provider: qwen
```

注意：
- `base_url` 对 Qwen-TTS 真实接口应使用 `api/v1`
- 不要误填成 `compatible-mode/v1`
- 默认 provider 保持 `edge`，这样不会影响现有语音链路
- `platform_overrides.telegram.provider: qwen` 可让 Telegram 语音回复走 qwen，而其他平台继续用 edge

### .env
```bash
DASHSCOPE_API_KEY=sk-...
```

### 安全写入 key（不把 secret 存进 skill）
不要把真实 `DASHSCOPE_API_KEY` 写进 Skill 文件、脚本仓库或聊天记录。

推荐安全写法：
```bash
cp ~/.hermes/.env ~/.hermes/.env.bak.$(date +%Y%m%d-%H%M%S)
python3 - <<'PY'
from pathlib import Path
import re
p = Path('/root/.hermes/.env')
text = p.read_text()
key_line = 'DASHSCOPE_API_KEY=替换成你的真实key\\n'
if 'DASHSCOPE_API_KEY=' in text:
    text = re.sub(r'(?m)^DASHSCOPE_API_KEY=.*\\n?', key_line, text)
else:
    text = text.rstrip('\\n') + '\\n\\n# DashScope / Qwen API Key (Alibaba Cloud Model Studio)\\n' + key_line
p.write_text(text)
print('updated', p)
PY
```

说明：
- Skill 只保留流程和占位符
- 真实 key 必须只放在 `~/.hermes/.env`
- 不要把真实 key 上传到 skill
- 可直接使用 skill 附带的交互式脚本：`scripts/set_dashscope_key.sh`

## 代码实现要点
在 `tools/tts_tool.py` 中：

1. 新增默认常量：
- `DEFAULT_QWEN_TTS_MODEL = "qwen3-tts-flash"`
- `DEFAULT_QWEN_TTS_VOICE = "Cherry"`
- `DEFAULT_QWEN_TTS_BASE_URL = "https://dashscope-intl.aliyuncs.com/api/v1"`

2. 新增 `_generate_qwen_tts(text, output_path, tts_config)`：
- 读取 `DASHSCOPE_API_KEY`
- 请求：
  - `POST https://dashscope-intl.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation`
- 请求体：
```json
{
  "model": "qwen3-tts-flash",
  "input": {
    "text": "你好，主人。",
    "voice": "Cherry",
    "language_type": "Chinese"
  }
}
```
- 兼容两种返回：
  - `output.audio.url`：下载音频文件
  - `output.audio.data`：base64 解码写入文件

3. 在 `text_to_speech_tool()` 中新增分发：
- `elif provider == "qwen": _generate_qwen_tts(...)`

4. Telegram 输出兼容：
- qwen 默认生成 `wav`
- 若需要 Telegram voice bubble，再走 ffmpeg 转 `ogg`

5. `check_tts_requirements()` 中补充：
- 存在 `DASHSCOPE_API_KEY` 时返回可用

## 真实联调命令
### 1）直接验证 DashScope 新加坡接口
```bash
set -a && source ~/.hermes/.env && set +a
python3 - <<'PY'
import os, requests
url = 'https://dashscope-intl.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation'
payload = {
  'model': 'qwen3-tts-flash',
  'input': {
    'text': '你好，主人。这是一条真实联调测试语音。',
    'voice': 'Cherry',
    'language_type': 'Chinese'
  }
}
resp = requests.post(url, headers={'Authorization': f"Bearer {os.getenv('DASHSCOPE_API_KEY','')}", 'Content-Type': 'application/json'}, json=payload, timeout=120)
print(resp.status_code)
print(resp.text)
PY
```

成功特征：
- HTTP `200`
- 返回里有 `output.audio.url`

### 2）不改默认 provider，临时强制 `text_to_speech` 走 qwen
```bash
set -a && source ~/.hermes/.env && set +a
source venv/bin/activate
python - <<'PY'
import json
from pathlib import Path
from unittest.mock import patch
from tools.tts_tool import text_to_speech_tool
out = Path('/tmp/hermes_qwen_tts_verified.wav')
if out.exists():
    out.unlink()
with patch('tools.tts_tool._load_tts_config', return_value={
    'provider': 'qwen',
    'qwen': {
        'model': 'qwen3-tts-flash',
        'voice': 'Cherry',
        'base_url': 'https://dashscope-intl.aliyuncs.com/api/v1',
        'language_type': 'Chinese'
    }
}):
    result = json.loads(text_to_speech_tool('你好，主人。Qwen TTS 已接通。', output_path=str(out)))
print(json.dumps(result, ensure_ascii=False))
print(f'EXISTS={out.exists()} SIZE={out.stat().st_size if out.exists() else 0}')
PY
```

成功特征：
- `success: true`
- `provider: qwen`
- 目标 wav 文件存在且大小大于 0

## 测试
建议至少跑：
```bash
source venv/bin/activate
python -m pytest tests/tools/test_tts_qwen.py -q
python -m pytest tests/tools/test_tts_mistral.py tests/tools/test_tts_speed.py -q
python -m py_compile tools/tts_tool.py tests/tools/test_tts_qwen.py
```

## 常见坑点
### 1. base_url 填错
❌ 错误：
- `https://dashscope-intl.aliyuncs.com/compatible-mode/v1`

✅ 正确：
- `https://dashscope-intl.aliyuncs.com/api/v1`

原因：Qwen-TTS 文档对应真实接口是 `/api/v1/services/aigc/multimodal-generation/generation`

### 2. 服务端成功返回但没有 `status_code`
真实返回可能没有顶层 `status_code`，但有：
- `output.audio.url`
- `request_id`

实测新加坡区成功响应示例特征：
```json
{
  "output": {
    "audio": {
      "data": "",
      "expires_at": 1776261107,
      "id": "audio_xxx",
      "url": "http://dashscope-result-sgp...wav"
    },
    "finish_reason": "stop"
  },
  "usage": {"characters": 46},
  "request_id": "67ea2c66-..."
}
```

所以不能机械要求 `status_code == 200` 才算成功，应该：
- 先看 HTTP 状态码
- 再看是否存在 `output.audio`
- 有 `audio.url` 或 `audio.data` 就按成功处理

### 3. API key 泄露 / 无效 key
❌ 不要把 `DASHSCOPE_API_KEY` 发到聊天里

✅ 正确做法：
- 自己写到 `~/.hermes/.env`
- 只告知“已更新 key”

实战判定规则：
- 如果真实请求返回 `401` 且响应里是 `InvalidApiKey`
- 问题通常不在 Hermes 代码，而在 key 本身无效 / 已失效 / 区域不匹配
- 新加坡区域应请求 `https://dashscope-intl.aliyuncs.com/api/v1/...`

### 4. Telegram 语音泡泡依赖 ffmpeg
qwen 默认输出 wav，Telegram 若要 voice bubble，需要 `ffmpeg` 转 `ogg`

安装命令（Ubuntu 22.04 实测可用）：
```bash
apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y ffmpeg
```

安装后成功特征：
- `ffmpeg -version` 可执行
- `text_to_speech_tool(..., HERMES_SESSION_PLATFORM=telegram)` 返回：
  - `file_path` 指向 `.ogg`
  - `media_tag` 包含 `[[audio_as_voice]]`
  - `voice_compatible: true`

### 5. 一键临时 qwen 测试脚本
可把以下脚本保存为：
- `~/.hermes/scripts/qwen_tts_smoketest.sh`

用途：
- 不改全局默认 provider
- 在理想情况下按 Telegram 平台规则跑一次 qwen TTS
- 方便快速验证 key、provider、ffmpeg、语音泡泡链路

运行示例：
```bash
~/.hermes/scripts/qwen_tts_smoketest.sh '你好，主人。这是一键脚本测试。'
```

### 5.1 重要实战修正：`qwen_tts_smoketest.sh` 不一定真的走 Qwen
这次实测踩到一个非常隐蔽但高频的坑：

- `~/.hermes/config.yaml` 里虽然已经配置了：
  - `tts.qwen.*`
  - 甚至 `tts.qwen.voice_clone.*`
- 但如果同时存在：
  - `tts.platform_overrides.telegram.provider: edge`

那么即使：
- `HERMES_SESSION_PLATFORM=telegram`
- 运行的是 `~/.hermes/scripts/qwen_tts_smoketest.sh`

最终 `text_to_speech_tool(...)` 仍然会回落到：
- `provider: edge`

也就是说：
- 这个 smoketest 脚本的“Telegram 场景验证”并不天然等于“Qwen 已被实际调用”。
- 一定要检查返回 JSON 里的 `provider` 字段，不能只看“成功生成了音频文件”。

#### 本轮实测证据
当配置里有：
```yaml
tts:
  provider: edge
  qwen:
    ...
  platform_overrides:
    telegram:
      provider: edge
```

执行：
```bash
bash /root/.hermes/scripts/qwen_tts_smoketest.sh '测试文本' /tmp/out.wav
```

可能返回：
```json
{
  "success": true,
  "provider": "edge",
  "file_path": "/tmp/out.ogg"
}
```

这说明：
- 生成成功 ≠ 走了 Qwen
- 更不等于走了 `voice_clone`

### 5.2 当你“这次必须强制走 Qwen”时，最稳做法
如果当前机器的 `config.yaml` 里 Telegram override 仍指向 `edge`，而你这次任务必须：
- 明确使用 `provider=qwen`
- 或明确使用 `tts.qwen.voice_clone`
- 且又不想直接改全局配置影响其他链路

推荐做法：
- 在一次性 Python 调用里 `patch('tools.tts_tool._load_tts_config', return_value=...)`
- 临时注入一份只用于当前任务的 qwen 配置
- 调完后立刻检查返回 JSON：
  - `provider == "qwen"`

最小模板：
```bash
source /root/.hermes/hermes-agent/venv/bin/activate
set -a && source /root/.hermes/.env && set +a
python - <<'PY'
import json
from pathlib import Path
from unittest.mock import patch
from tools.tts_tool import text_to_speech_tool

out = Path('/tmp/qwen_force.wav')
if out.exists():
    out.unlink()

config = {
    'provider': 'qwen',
    'qwen': {
        'model': 'qwen3-tts-instruct-flash',
        'voice': 'Bella',
        'format': 'wav',
        'base_url': 'https://dashscope-intl.aliyuncs.com/api/v1',
        'language_type': 'Chinese',
        'instructions': '使用自然、沉稳、清晰、偏男性化的中文声音说话。',
        'optimize_instructions': True,
        'voice_clone': {
            'enabled': True,
            'voice': 'your-cloned-voice-id',
            'target_model': 'qwen3-tts-vc-2026-01-22',
            'preferred_name': 'your-name',
            'reference_audio_path': '/path/to/reference.wav',
            'fallback_voice': 'Bella',
            'fallback_model': 'qwen3-tts-instruct-flash',
        },
    },
}

with patch('tools.tts_tool._load_tts_config', return_value=config):
    result = json.loads(text_to_speech_tool('测试文本', output_path=str(out)))
print(json.dumps(result, ensure_ascii=False))
PY
```

成功判定标准：
- 返回里必须明确出现：
  - `"provider": "qwen"`
- 不要只看有没有音频文件

### 5.3 适用场景
这个“临时 patch 强制 qwen”方法特别适合：
- 正在做视频旁白批量生产
- 当前会话只想对某一条 clip 强制使用 Qwen / voice clone
- 不想改全局 `config.yaml` 影响 Hermes 其它 Telegram 语音回复
- 需要先验证“主人要求的这条声音”到底是不是 Qwen 真出的

### 5.4 已验证经验
- `qwen_tts_smoketest.sh` 是方便入口，但不是“Qwen 已被实际调用”的铁证。
- 真正的铁证是：返回 JSON 里的 `provider`。
- 当 Telegram override 指向 edge 时，最稳妥方法不是争论配置，而是对单次任务直接 patch `_load_tts_config`。
- 这种方式尤其适合“短视频单条旁白合成”这类临时强制要求。

### 6. 已验证的 Qwen 音色
新加坡区 Qwen-TTS 接口实测：

可用：
- `Cherry`
- `Serena`
- `Bella`

不可用：
- `Qianxue`
- `千雪`

不可用时服务端会返回：
- HTTP `400`
- `code: InvalidParameter`
- `message: Invalid voice specified`

所以遇到用户口头指定某个音色时，不要想当然直接改配置；应先用真实 API 做一次最小请求验证该 voice 名是否存在。

### 7. 音色选择不要靠描述，要靠真实试听样本
当用户说“换个更自然的女声”“这个声音我听不出来变化”时：

1. 不要只靠名字判断音色风格。
2. 先批量探测候选 voice 是否被当前区域接口接受。
3. 再生成 2~3 条真实语音样本让用户直接试听对比。
4. 用户选定后，再改 `~/.hermes/config.yaml` 里的 `tts.qwen.voice`。
5. 改完后必须在 **Telegram 场景** 再验证一次，不能只在普通 shell 环境验证。

#### 批量探测 voice 是否可用（新加坡区）
```bash
set -a && source ~/.hermes/.env && set +a
python3 - <<'PY'
import os, requests
url='https://dashscope-intl.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation'
candidates=['Cherry','Serena','Bella','Qianxue','千雪']
for voice in candidates:
    payload={
      'model':'qwen3-tts-flash',
      'input':{'text':'你好，主人。这是测试音色。','voice':voice,'language_type':'Chinese'}
    }
    resp=requests.post(url, headers={'Authorization':f"Bearer {os.getenv('DASHSCOPE_API_KEY','')}",'Content-Type':'application/json'}, json=payload, timeout=120)
    print(voice, resp.status_code, resp.text[:300])
PY
```

#### 生成 3 条对比样本给用户试听
```bash
set -a && source ~/.hermes/.env && set +a
source venv/bin/activate
python - <<'PY'
import json
from pathlib import Path
from unittest.mock import patch
from tools.tts_tool import text_to_speech_tool
voices = ['Cherry', 'Serena', 'Bella']
base = Path('/tmp/qwen_voice_compare')
base.mkdir(parents=True, exist_ok=True)
for voice in voices:
    out = base / f'{voice.lower()}.wav'
    with patch('tools.tts_tool._load_tts_config', return_value={
        'provider': 'qwen',
        'qwen': {
            'model': 'qwen3-tts-instruct-flash',
            'voice': voice,
            'base_url': 'https://dashscope-intl.aliyuncs.com/api/v1',
            'language_type': 'Chinese',
            'instructions': '使用自然、温柔、清晰、偏年轻的中文女声说话，语速适中，不要夸张，不要播音腔，像真人聊天一样自然。',
            'optimize_instructions': True,
        }
    }), patch('gateway.session_context.get_session_env', return_value='telegram'):
        result = json.loads(text_to_speech_tool(f'主人，我是 {voice} 音色，你听听我和其他声音有什么区别。', output_path=str(out)))
    print(voice, result['file_path'])
PY
```

#### 重要验证边界
- 普通 shell 环境下直接调用 `text_to_speech_tool(...)`，可能会回落到全局默认 provider（例如 edge）。
- 若要验证 Telegram 实际会听到什么，必须带：
  - `HERMES_SESSION_PLATFORM=telegram`
  - 或 mock `gateway.session_context.get_session_env -> 'telegram'`
- 只有这样，`tts.platform_overrides.telegram.provider=qwen` 才会真正生效。

#### 已验证经验
- 用户最终听感判断比 voice 名称更重要。
- 同样的 instruction 下，`Cherry / Serena / Bella` 都能成功生成，但用户未必能明显分辨；因此最稳妥方法仍是“直接发样本对比”。

### 8. 重要修正：不能把“男旁白 instructions”当成“已经变成男声”
本轮实测新增一个非常关键的坑：

- 如果底层 voice 仍然是 `Bella` 这类女声音色
- 即使把 instructions 写成“年轻男性旁白 / 男声叙事感”
- 最终听感仍然可能明显是女声底子

也就是说：
- `instructions` 只能调说话风格
- 不能把一个女声音色真正变成稳定男声

#### 本轮实测结论
- 用 `Bella + 男旁白 instructions` 生成的 clip 旁白，用户仍会直接听成女声
- 真正解决方式不是继续改提示词，而是：
  1. 查询当前账号可用的 Qwen clone voice
  2. 直接切到明确的男声 clone voice
  3. 再重生成成片

#### 推荐做法
先列出现有 clone：
```bash
set -a && source ~/.hermes/.env && set +a
python3 - <<'PY'
import os, requests
url='https://dashscope-intl.aliyuncs.com/api/v1/services/audio/tts/customization'
headers={'Authorization':f"Bearer {os.getenv('DASHSCOPE_API_KEY','')}",'Content-Type':'application/json'}
payload={'model':'qwen-voice-enrollment','input':{'action':'list'}}
r=requests.post(url, headers=headers, json=payload, timeout=120)
print(r.status_code)
print(r.text)
PY
```

如果 list 返回了已存在的男声 clone，例如：
- `qwen-tts-vc-stevetest-voice-...`

则真正合成时应直接把：
- `model` 切到 `qwen3-tts-vc-2026-01-22`
- `voice` 切到该 clone voice

而不是继续使用：
- `qwen3-tts-instruct-flash + Bella`

#### 实战规则
- 用户说“统一改成男声”时，优先检查是否已有男声 clone。
- 若已有 clone，默认直接使用 clone voice，而不是靠 instructions 硬拗。
- 若没有 clone，再考虑：
  - 重新做男声 voice cloning
  - 或在可用官方 voice 里重新试听筛选

#### 一句话经验
- `Bella + 男声 instructions != 男声`
- `男声 clone voice + vc 模型 = 才是真男声`

## Qwen Voice Cloning 与 CosyVoice 的边界（重要修正）
后续如果用户问“阿里云能不能做声音克隆”，不要再把结论简单说成“只有 CosyVoice 可以”。公开文档已确认：

- Qwen 体系本身也有独立的 `Qwen voice cloning API reference`
- CosyVoice 体系也有自己的 `voice cloning and design API`
- 两者是并行能力线，不是同一个接口

### 当前已确认的 Qwen voice cloning 文档事实
官方文档标题：
- `Qwen voice cloning API reference`

文档明确说明：
- Voice cloning lets you clone voices without training.
- 提供 `10–20 秒` 音频可生成相似自然的自定义声音
- 流程是“两步走”：先 clone，再 synthesis

### 2026-04 实测修正（很重要）
对国际站接口实测后，以下字段和行为已确认：

1. voice clone create/list 都是这个 endpoint：
- `POST https://dashscope-intl.aliyuncs.com/api/v1/services/audio/tts/customization`

2. create 请求体的关键字段不是 `prefix`，而是：
- `input.preferred_name`
- `input.target_model`
- `input.audio.data`

3. `input.audio.data` 实测可直接传一个公网可访问的音频 URL 字符串，例如：
```json
{
  "model": "qwen-voice-enrollment",
  "input": {
    "action": "create",
    "target_model": "qwen3-tts-vc-2026-01-22",
    "preferred_name": "stevetest",
    "audio": {
      "data": "https://example.com/sample.wav"
    }
  }
}
```

4. create 是同步返回的；当前账号如果强行加：
- `X-DashScope-Async: enable`
会返回：
- `403 AccessDenied: current user api does not support asynchronous calls`

所以后续默认不要再给这个接口盲目加 `X-DashScope-Async: enable`。

5. 实测中，以下写法会失败：
- `input.url`
- `input.audio.url`
- `input.audio.data = base64原文`
- `input.audio.data = data:audio/wav;base64,...`

当前最稳妥做法仍是：
- 先把参考音频放到一个公网可访问 URL
- 再把该 URL 作为 `input.audio.data` 传给 create

6. list 实测最小请求：
```json
{
  "model": "qwen-voice-enrollment",
  "input": {
    "action": "list"
  }
}
```

7. create 成功响应会直接返回：
- `output.voice`
- `output.target_model`
而不是必须再轮询 task。示例特征：
```json
{
  "output": {
    "target_model": "qwen3-tts-vc-2026-01-22",
    "voice": "qwen-tts-vc-stevetest-voice-..."
  },
  "usage": {"count": 1},
  "request_id": "..."
}
```

### Qwen voice cloning 的关键模型
1. 克隆模型固定：
- `qwen-voice-enrollment`

2. 后续驱动合成的目标模型必须与克隆时 `target_model` 一致，可选模型至少包括：
- `qwen3-tts-vc-realtime-2026-01-15`
- `qwen3-tts-vc-realtime-2025-11-27`
- `qwen3-tts-vc-2026-01-22`

3. `qwen3-tts-vc-2026-01-22` 合成实测通过的最小 payload 有两种：

方式 A：把 clone voice 放在 `input.voice`
```json
{
  "model": "qwen3-tts-vc-2026-01-22",
  "input": {
    "text": "你好，主人。这是一段语音克隆测试。",
    "voice": "qwen-tts-vc-xxxx",
    "language_type": "Chinese"
  }
}
```

方式 B：把 clone voice 放在 `parameters.voice`
```json
{
  "model": "qwen3-tts-vc-2026-01-22",
  "input": {
    "text": "你好，主人。这是一段语音克隆测试。"
  },
  "parameters": {
    "voice": "qwen-tts-vc-xxxx",
    "format": "wav",
    "sample_rate": 24000
  }
}
```

两种方式在 2026-04 实测都返回 200 和 `output.audio.url`；最简单可直接优先用方式 A。

### Qwen voice cloning 国际站接口
```bash
POST https://dashscope-intl.aliyuncs.com/api/v1/services/audio/tts/customization
```

已确认支持动作：
- `create`
- `list`
- `delete`

### 音频要求（文档公开要求）
- 格式：`WAV(16-bit) / MP3 / M4A`
- 推荐时长：`10–20 秒`，最长 `60 秒`
- 文件大小：`< 10 MB`
- 采样率：`>= 24 kHz`
- 声道：`Mono`
- 内容：至少 `3 秒` 连续清晰人声；尽量无噪声、无背景音乐、无其他人声；正常说话，不要唱歌

### 实战结论
- 普通 `qwen3-tts-flash / qwen3-tts-instruct-flash` 文本转语音，不等于整个 Qwen 语音体系
- 如果用户要“固定官方音色 + 风格指令”，走当前 skill 里的普通 Qwen-TTS 流程
- 如果用户要“拿一段真人参考音频去克隆声线”，优先考虑：
  - `Qwen voice cloning API`
  - 或 `CosyVoice voice cloning/design API`
- 回答用户时要明确区分“普通 TTS”与“voice cloning”两条链路，避免误判

## Hermes 内建 Qwen voice cloning 扩展（2026-04 新增经验）
当用户不只是要固定音色，而是要“克隆我的声音”时，可以直接扩展现有 `tools/tts_tool.py`，不必单独再造一套平行脚本系统。

### 已验证可复用实现
在 `tools/tts_tool.py` 里新增以下函数：
- `qwen_create_voice_clone(reference_audio_path, tts_config, preferred_name=None, target_model=None, audio_mime_type=None)`
- `qwen_list_voice_clones(tts_config, page_size=10, page_index=0)`
- `qwen_delete_voice_clone(voice, tts_config)`
- `_resolve_qwen_voice_settings(tts_config)`

同时保留原有 `_generate_qwen_tts()`，但在真正发 synthesis 请求前，先通过 `_resolve_qwen_voice_settings()` 决定：
- 走普通 voice（如 `Bella`）
- 还是走 cloned voice（如 `voice_clone_xxx`）

### 推荐配置结构
```yaml
tts:
  provider: edge
  platform_overrides:
    telegram:
      provider: qwen
  qwen:
    model: qwen3-tts-flash
    voice: Bella
    base_url: https://dashscope-intl.aliyuncs.com/api/v1
    language_type: Chinese
    voice_clone:
      enabled: true
      reference_audio_path: /path/to/your_voice.mp3
      target_model: qwen3-tts-vc-2026-01-22
      preferred_name: steve
      fallback_voice: Bella
      fallback_model: qwen3-tts-flash
```

### 两种 clone 接法
1. 已有 clone voice ID：
```yaml
qwen:
  voice_clone:
    enabled: true
    voice: yourVoiceId
    target_model: qwen3-tts-vc-2026-01-22
```

2. 只有本地参考音频：
```yaml
qwen:
  voice_clone:
    enabled: true
    reference_audio_path: /path/to/voice.mp3
    preferred_name: myclone
    target_model: qwen3-tts-vc-2026-01-22
```

第二种模式下，代码应自动：
- 读取本地音频
- base64 编码成 data URI
- 调用 `qwen-voice-enrollment` 做 `create`
- 缓存返回的 `voice`
- 再调用 synthesis 模型做真正发音

### 缓存经验（避免重复创建 voice）
实战里应加入本地缓存，而不是每次都重新 clone：
- 参考音频路径
- 文件大小
- mtime
- preferred_name
- target_model

可把这些拼成 fingerprint，再写入：
- `~/.hermes/cache/audio/qwen_voice_clones.json`

这样同一个样本音频不会反复占用 voice quota。

### 失败回退策略（很重要）
如果 clone 创建失败，不要让整条 TTS 链路报废；应自动回退到普通 voice：
- `fallback_model`
- `fallback_voice`
- 如果没单独配置，就退回 `tts.qwen.model / tts.qwen.voice`

适用场景：
- 参考音频路径不存在
- API 报错
- quota 不足
- clone voice 已失效

### 已验证的最小脚本
新增脚本：
- `scripts/qwen_voice_clone_smoketest.py`

推荐命令：
```bash
source venv/bin/activate
python scripts/qwen_voice_clone_smoketest.py create --audio /path/to/voice.mp3 --name steve
python scripts/qwen_voice_clone_smoketest.py synth --audio /path/to/voice.mp3 --name steve --text '你好，主人，这是克隆测试。' --output /tmp/steve_clone.wav
python scripts/qwen_voice_clone_smoketest.py list
python scripts/qwen_voice_clone_smoketest.py delete --voice yourVoiceId
```

这个脚本适合先验证：
- API key 是否有效
- clone/create/list/delete 是否通
- synthesis 的 target_model 是否匹配

### 本轮新增测试点
`tests/tools/test_tts_qwen.py` 里建议至少覆盖：
- create: 提交 data URI 并成功返回 `voice`
- list: `action=list`
- delete: `action=delete`
- 已有 clone voice 时 synthesis 走 `qwen3-tts-vc-*`
- 只有参考音频时自动先 clone 再 synthesis
- clone 失败时自动 fallback 到 `Bella` / 普通模型

实测回归建议：
```bash
source venv/bin/activate
python -m py_compile tools/tts_tool.py scripts/qwen_voice_clone_smoketest.py tests/tools/test_tts_qwen.py
python -m pytest tests/tools/test_tts_qwen.py -q
python -m pytest tests/tools/test_tts_mistral.py tests/tools/test_tts_speed.py -q
```

### 关键经验修正
- 不要再把“Qwen voice cloning”误说成“只有 CosyVoice 才有”
- Qwen 自己就有单独的 `voice cloning API`
- `qwen3-tts-flash` 这类普通 TTS 模型，不等于整个 Qwen 语音体系
- 真正做 clone 时，要改用：
  - enrollment：`qwen-voice-enrollment`
  - synthesis：`qwen3-tts-vc-*`
- clone 时的 `target_model` 必须与后续 synthesis 模型一致，否则会失败

### Telegram 语音样本获取与服务器落盘路径（本轮新增，实战很重要）
如果用户说“我已经把语音发到 Telegram 里了，你直接拿去克隆”，先不要假设问题一定出在“没保存到服务器”。

已验证经验：
- Telegram 适配器实际上已经会把用户语音缓存到本机音频目录：
  - `msg.voice` -> `cache_audio_from_bytes(..., ext='.ogg')`
  - `msg.audio` -> `cache_audio_from_bytes(..., ext='.mp3')`
- 真正的问题可能不是“没落盘”，而是：
  - 网关后续只把 STT 转写文本注入给 agent
  - 没把“原始音频文件路径”一起注入上下文
- 这种情况下，agent 看起来像“只收到转写”，但其实服务器上已经有音频缓存文件

#### 推荐修复方式
在 `gateway/run.py` 的 `_enrich_message_with_transcription()` 里，把原始音频路径一起写入注入文案。

推荐改法：
- 成功转写时，从原来：
  - `[The user sent a voice message~ Here's what they said: "..."]`
- 改成：
  - `[The user sent a voice message. The original audio file is saved at: /abs/path/audio_xxx.ogg. Here's what they said: "..."]`

同时在以下失败分支也保留路径：
- 没有 STT provider
- 转写报错
- 异常中断

这样后续即使 STT 失败，agent 仍然能拿到服务器上的原始音频文件，继续做：
- voice cloning
- 音频转码
- 手动校验
- 交给别的脚本继续处理

#### 推荐测试
在 `tests/gateway/test_stt_config.py` 里至少补两类断言：
1. 成功转写后，注入文本里包含音频路径，例如：
- `/tmp/queued-voice.ogg`
2. 转写失败时，错误说明里也包含音频路径，例如：
- `/tmp/broken-voice.ogg`

#### 已验证结论
- 修复前：agent 往往只能看到转写文本，看不到原始音频路径
- 修复后：用户后续再发 Telegram 语音时，agent 应该能直接从上下文里看到服务器缓存路径
- 这种修复属于代码变更，必须重启 gateway 才会生效

#### 若尚未修复代码的临时兜底
如果当前环境还是旧逻辑：
1. 先在服务器上搜索常见落盘位置和音频后缀，确认缓存文件是否已经存在。
2. 若上下文里仍无路径，不要假装已经拿到附件。
3. 明确告诉用户：当前缺的是“原始音频文件路径可见性”，不是转写文本。
4. 必要时请用户：
   - 把语音另存为文件后给出服务器路径
   - 或直接上传为音频文件/附件（而不是只发语音气泡）

这个点很关键：
- “Telegram 语音已经被缓存到服务器”
- 不等于
- “agent 当前上下文已经能看到那个缓存路径”

如果要让后续语音克隆流畅可用，优先修补路径注入链路，而不是一味让用户反复重新上传音频。

## 验证
### 验证 1：默认 provider 未被破坏
检查：
```bash
grep -n "provider:" ~/.hermes/config.yaml | head
```
应仍看到：
- `tts.provider: edge`

### 验证 2：qwen 可真实出音频
检查：
- DashScope 真实请求返回 200
- `text_to_speech_tool` 临时走 qwen 后能生成 wav 文件

### 验证 3：clone 链路可用
检查：
- `python scripts/qwen_voice_clone_smoketest.py synth --audio ... --text ...`
- 返回中有 `voice`
- 输出音频文件存在且大小大于 0

### 验证 4：Hermes 代码可维护
检查测试：
- `tests/tools/test_tts_qwen.py` 通过
- 原有 TTS 测试不回归

---
继承自/参考: skill-authoring, Alibaba Cloud Model Studio Qwen-TTS 文档, Qwen voice cloning API reference, CosyVoice voice cloning/design API 文档
