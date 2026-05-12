# Ai Shortfilm Jimeng Qwen End To End Pipeline

用分镜脚本驱动 Jimeng 逐段生成短片，再用 Qwen TTS 做中文旁白，逐段合成、全片拼接、加字幕并一键发布到多平台的完整复用流程。

## Files
- `SKILL.md`: main Hermes skill instructions.
- `references/`: supporting notes if present.
- `templates/`: reusable templates if present.
- `scripts/`: helper scripts if present.

## Safety
This public package intentionally excludes runtime credentials and local secret files. Configure credentials in your own local environment; never commit real API keys.
