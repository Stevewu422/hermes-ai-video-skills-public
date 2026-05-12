<!-- Archived from skill: hermes-qwen-default-clone-voice; absorbed into umbrella: hermes-qwen-tts-integration. -->

---
name: hermes-qwen-default-clone-voice
description: 将已创建好的 Qwen voice clone 固定为 Hermes 默认语音回复声线，并保留样本、验证生效、沉淀配置。
tags: [hermes, tts, qwen, voice-clone, telegram]
version: 1.0
author: Hermes Agent
---

# Hermes 默认使用已存在的 Qwen Clone Voice

## 何时使用
- 用户已经完成一次 Qwen voice cloning
- 用户要求以后默认语音回复都走这个 clone 声线
- 需要把配置固化到 `~/.hermes/config.yaml`
- 需要保留参考样本与试听文件，避免后续丢失

## 风险提醒
- 修改 `~/.hermes/config.yaml` 前必须先备份
- 如果不同 agent 使用的是不同 `HERMES_HOME` / 不同 config，则需要分别配置，不能假设“所有 agent 自动继承”
- 如果 clone voice 失效，当前实现会 fallback 到普通 Qwen voice

## 已验证环境
- Hermes 主配置：`/root/.hermes/config.yaml`
- TTS 实现：`/root/.hermes/hermes-agent/tools/tts_tool.py`
- Qwen voice clone 支持已内建在 `tts_tool.py`

## 标准步骤
### 1）先备份配置
```bash
~/.hermes/scripts/backup_config.sh
```

### 2）把样本与试听文件放到稳定目录
建议目录：
- `/root/.hermes/voice_clones/<name>/original_sample.mp3`
- `/root/.hermes/voice_clones/<name>/reference_24k_mono.wav`
- `/root/.hermes/voice_clones/<name>/clone_preview.wav`
- `/root/.hermes/voice_clones/<name>/clone_preview.ogg`

示例：
```bash
mkdir -p /root/.hermes/voice_clones/steve
cp -f /root/.hermes/audio_cache/audio_xxx.mp3 /root/.hermes/voice_clones/steve/original_sample.mp3
cp -f /tmp/qwen_voice_clone_test/reference.wav /root/.hermes/voice_clones/steve/reference_24k_mono.wav
```

### 3）在 `~/.hermes/config.yaml` 里固定 clone voice
核心原则：
- `tts.provider` 仍可保持 `edge`
- 让 `tts.platform_overrides.telegram.provider = qwen`
- 在 `tts.qwen.voice_clone` 中固定已存在的 `voice`

推荐结构：
```yaml
tts:
  provider: edge
  edge:
    voice: zh-CN-XiaoxiaoNeural
  qwen:
    model: qwen3-tts-instruct-flash
    voice: Bella
    format: wav
    base_url: https://dashscope-intl.aliyuncs.com/api/v1
    language_type: Chinese
    instructions: 使用自然、温柔、清晰、偏年轻的中文女声说话，语速适中，不要夸张，不要播音腔，像真人聊天一样自然。
    optimize_instructions: true
    voice_clone:
      enabled: true
      voice: qwen-tts-vc-xxxx
      target_model: qwen3-tts-vc-2026-01-22
      preferred_name: stevetest
      reference_audio_path: /root/.hermes/voice_clones/steve/reference_24k_mono.wav
      fallback_voice: Bella
      fallback_model: qwen3-tts-instruct-flash
  platform_overrides:
    telegram:
      provider: qwen
```

### 4）验证配置解析是否真的命中 clone
```bash
python3 - <<'PY'
import json
from tools.tts_tool import _load_tts_config, _apply_platform_tts_override, _resolve_qwen_voice_settings
cfg=_load_tts_config()
telegram_cfg=_apply_platform_tts_override(cfg, 'telegram')
print(json.dumps({
  'provider': telegram_cfg.get('provider'),
  'voice_settings': _resolve_qwen_voice_settings(telegram_cfg)
}, ensure_ascii=False, indent=2))
PY
```

成功特征：
- `provider = qwen`
- `voice_settings.clone_active = true`
- `voice_settings.voice = 目标 clone voice id`
- `voice_settings.model = qwen3-tts-vc-*`

### 5）真实生成一条验证语音
注意要带环境变量：
```bash
set -a && source /root/.hermes/.env && set +a
HERMES_SESSION_PLATFORM=telegram python3 - <<'PY'
import json
from tools.tts_tool import text_to_speech_tool
result = json.loads(text_to_speech_tool('主人，这是一条固定克隆音色接管后的验证语音。', output_path='/root/.hermes/audio_cache/clone_default_verify.ogg'))
print(json.dumps(result, ensure_ascii=False, indent=2))
PY
```

成功特征：
- `success: true`
- `provider: qwen`
- 输出文件存在

## 已验证经验
### 1. 如果配置里已经写死 `voice_clone.voice`
`tts_tool.py` 会直接走 clone，不会重新 create voice，也就不会再次依赖公网样本 URL。

### 2. 如果只配 `reference_audio_path` 不配 `voice`
当前代码会尝试重新 clone；这可能依赖 create API 的输入格式和样本 URL，可变数更大。

所以：
- 生产/长期配置优先写死现成的 `voice`
- `reference_audio_path` 仅作为留档与兜底资料保留

### 3. 当前实现的 fallback 机制
若 clone voice 出错，会回退到：
- `voice_clone.fallback_model`
- `voice_clone.fallback_voice`

这能避免整条 TTS 链路完全不可用。

## 适用范围说明
- 对所有共享同一个 `~/.hermes/config.yaml` 的 Hermes / agent 实例有效
- 若某个 agent 用独立 `HERMES_HOME`、独立 config 或自定义环境变量覆盖 provider，则需要单独同步

## 验证清单
- 已备份 config
- 稳定目录下已保存 original/reference/preview 文件
- `voice_clone.enabled = true`
- `voice_clone.voice = 正确 clone id`
- `platform_overrides.telegram.provider = qwen`
- `_resolve_qwen_voice_settings()` 返回 `clone_active: true`
- 真实 `text_to_speech_tool()` 返回成功

## 当前已落地示例
- clone voice id: `qwen-tts-vc-stevetest-voice-20260415031920138-7089`
- stable sample dir: `/root/.hermes/voice_clones/steve/`

