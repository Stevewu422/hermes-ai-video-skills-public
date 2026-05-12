# Volc Jimeng Video V30 Pro

用本机现成脚本 scripts/jimeng_video_v30_pro.py 调用火山引擎即梦视频3.0 Pro（jimeng_ti2v_v30_pro）生成视频；优先复用 /root/.openclaw/secrets/volcengine.env，不走 Dreamina CLI 登录流。

## Files
- `SKILL.md`: main Hermes skill instructions.
- `references/`: supporting notes if present.
- `templates/`: reusable templates if present.
- `scripts/`: helper scripts if present.

## Safety
This public package intentionally excludes runtime credentials and local secret files. Configure credentials in your own local environment; never commit real API keys.
