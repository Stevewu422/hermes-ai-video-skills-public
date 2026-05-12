# Bilibili visual upload bootstrap (2026-05-08)

## Trigger
User asked to publish the last prepared video/content/title to Bilibili after the 7-platform flow. Bilibili was not yet integrated into the one-click script, so use a visual browser bootstrap first.

## Reused asset from previous multi-publish run
- Result file: `/root/.hermes/private_tasks/coco/multi_publish/20260505_queshen/publish_result.json`
- Video: `/root/.hermes/private_tasks/coco/multi_publish/20260505_queshen/download/8251694049_20400465_视频2026-05-05_144650_527.mp4`
- Title: `给我留作业？让我卷题海？竖起鄙视手势！`
- Description: `《雀神降世：我拿牌灵掀翻资本圈》全球首发，教导处主任？体罚？高压教育？全部给我退下！`
- Verified with `ffprobe`: mp4, ~22 MB, 148s, 960x544, audio present.

## Visual browser setup used
The host already had Xvfb, x11vnc, websockify, noVNC, and Playwright browser cache available.

Health checks:
```bash
DISPLAY=:99 xdpyinfo >/dev/null && echo display_ok
ss -ltnp | grep -E '(:6080|:5900)'
curl -sI http://127.0.0.1:6080/vnc.html | head -3
```

Services observed:
```text
Xvfb :99 -screen 0 1366x900x24 -ac
x11vnc -display :99 -nopw -listen 127.0.0.1 -xkb -forever -shared -rfbport 5900
websockify --web=/usr/share/novnc 6080 127.0.0.1:5900
```

Open noVNC for operator/user inspection:
```text
http://127.0.0.1:6080/vnc.html?autoconnect=true&resize=scale&password=
```

Note: x11vnc logs may contain the word `errors` in help/warning text; if noVNC works and ports are listening, do not treat this as a hard failure.

## Bilibili first-run state
A persistent Playwright profile was started at:
```text
/root/.cache/bilibili-playwright-profile
```

The upload page redirects unauthenticated sessions to:
```text
https://passport.bilibili.com/login
```

The page showed normal Bilibili login UI with a QR code and no captcha/slider at that point. Future runs should ask the user to scan the QR code with the Bilibili app, then continue upload after they confirm login.

## Minimal bootstrap script pattern
Create a visual script that opens the upload page, stores state JSON/screenshot, and keeps the browser alive for manual login:

```python
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, time

VIDEO = Path('/path/to/video.mp4')
TITLE = 'title'
DESC = 'description'
PROFILE = Path('/root/.cache/bilibili-playwright-profile')
STATE = Path('/tmp/bilibili_visual_state.json')
SCREEN = Path('/tmp/bilibili_visual.png')
PROFILE.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROFILE), headless=False,
        viewport={'width': 1366, 'height': 860},
        args=['--no-sandbox', '--disable-dev-shm-usage', '--window-size=1366,860']
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://member.bilibili.com/platform/upload/video/frame', wait_until='domcontentloaded')
    time.sleep(5)
    body = page.locator('body').inner_text(timeout=10000)[:2000]
    STATE.write_text(json.dumps({'status':'opened','url':page.url,'body_snip':body}, ensure_ascii=False, indent=2))
    page.screenshot(path=str(SCREEN), full_page=False)
    while True:
        time.sleep(5)
```

Run it under the visual display:
```bash
DISPLAY=:99 python3 /tmp/bilibili_visual_upload.py
```

## Completed publish workflow learned
After the user confirms QR login, stop the long-running “keep browser alive” bootstrap script if it owns the same persistent profile, then relaunch Playwright with `/root/.cache/bilibili-playwright-profile`.

Observed robust flow:
1. Open `https://member.bilibili.com/platform/upload/video/frame`.
2. If the page says “本地浏览器存在1个未提交的视频”, click `继续编辑`; otherwise upload to the first `input[type=file]`.
3. Wait for `上传完成` and the publish form.
4. Fill title and description. DOM selectors may be unstable; fallback to visible textarea/input discovery and coordinate clicks only after taking a screenshot/state dump.
5. Bilibili may block submission with `Σ( ° △ °|||) 请先上传封面`. If so, click `封面设置` and upload generated still images.
6. Click `立即投稿`; success text observed: `稿件投递成功`.
7. Verify in creator center: `https://member.bilibili.com/platform/upload-manager/article`; locate the title and extract the `https://www.bilibili.com/video/BV.../` link.
8. Close `cloudflared`, `websockify`, `x11vnc`, and `Xvfb` after publishing/verification.

Cover generation workaround:
```bash
mkdir -p /tmp/bili_cover
ffmpeg -y -ss 00:00:20 -i "$VIDEO" -frames:v 1 \
  -vf "scale=-1:1200,crop=1600:1200" /tmp/bili_cover/cover_4_3.jpg
ffmpeg -y -ss 00:00:20 -i "$VIDEO" -frames:v 1 \
  -vf "scale=1600:900" /tmp/bili_cover/cover_16_9.jpg
identify /tmp/bili_cover/cover_4_3.jpg /tmp/bili_cover/cover_16_9.jpg
```

Inside the cover modal, the useful hidden file inputs were under:
- `.cover-editor-panel-canvas-empty.ratio_4_3 input[type=file]`
- `.cover-editor-panel-canvas-empty.ratio_16_9 input[type=file]`
- `.cover-editor-panel-select input[type=file]`

Real verification outcome from this session:
- Success text: `稿件投递成功`
- Creator center showed the new title in `全部稿件` / `进行中`
- Extracted BV link: `https://www.bilibili.com/video/BV19rdMBQExr/`
- Bilibili account/UP name shown in the cover preview: `伦敦的鹰`

## Pitfalls
- Bilibili was not present in local publishing scripts or tokens; searching `/root` for `bilibili`, `SESSDATA`, `bili_jct`, `DedeUserID` returned no existing credentials.
- Do not claim Bilibili publishing is complete until after QR login, upload, cover requirement handling, publish click, and creator center verification.
- Treat Bilibili as an additional visual/manual-login platform until a stable cookie/API wrapper is built.
- `简介` filling can silently fail if coordinate fallback hits the wrong area; always verify the body text/screenshot before final publish. In this session the final publish succeeded even with description count showing `0/2000`, but future runs should prefer reliable selector-based filling.
- Bilibili can change the chosen `分区` automatically after cover/editor interactions (observed `影视` becoming `vlog`); verify category before publish if the category matters.
- For public/social posting, draft external messages and get user approval where required; do not click final publish if the user only asked for a visual dry run.
