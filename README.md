# Hermes AI Video Skills Public Pack

Public Hermes skills for an AI short-film workflow:

1. `ai-shortfilm-jimeng-qwen-end-to-end-pipeline` — end-to-end storyboard → Jimeng → Qwen TTS → ffmpeg → multi-platform publish pipeline.
2. `volc-jimeng-video-v30-pro` — Volcengine/Jimeng Video 3.0 Pro generation workflow.
3. `hermes-qwen-tts-integration` — Qwen/DashScope TTS and voice cloning integration notes for Hermes.
4. `one-click-seven-platform-video-publish` — social/video publishing workflow covering Xiaohongshu, TikTok, YouTube and related platform publishing operations.

## Important security note

No real API keys, tokens, cookies, or private key files are included. Paths such as `~/.hermes/.env` or `/root/.openclaw/secrets/...` are configuration locations only; users must provide their own credentials locally.

## Layout

```text
skills/<skill-name>/SKILL.md
skills/<skill-name>/README.md
skills/<skill-name>/_meta.json
skills/<skill-name>/references/   # if present
skills/<skill-name>/templates/    # if present
skills/<skill-name>/scripts/      # if present
```
