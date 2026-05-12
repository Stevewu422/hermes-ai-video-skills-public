<!-- Archived from skill: tiktok-studio-web-upload-via-remote-browser; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: tiktok-studio-web-upload-via-remote-browser
description: Use a persistent remote Chromium session plus noVNC/cloudflared to log into TikTok Studio, upload a video from Linux/VPS, handle common web upload blockers, and stop before/at final Post confirmation.
tags: [tiktok, tiktok-studio, browser-automation, remote-desktop, upload, cloudflared]
version: 1.0
author: Hermes Agent
---

# TikTok Studio 网页上传（远程浏览器 + 持久化 profile）

## 何时使用
- 用户想走 TikTok Studio 网页上传，而不是官方 Content Posting API
- 服务器/VPS 无桌面，需要让用户扫码登录 TikTok
- 需要先把视频推进到网页编辑页，再由用户确认是否最终 Post

## 核心经验
1. TikTok Studio 网页直传可以走通，但要先人工扫码登录。
2. `.MOV` 文件即使内部已是 H.264 + AAC，也可能在网页端触发通用错误 `Something went wrong`。
3. 遇到 `.MOV` 通用错时，优先做 **无损 remux 到 .mp4** 再试：
   `ffmpeg -y -i input.MOV -c copy output.mp4`
4. 登录成功后，必须复用 **同一个 persistent Chromium profile**；不要新开第二个占同一 profile 的实例，否则会遇到 `SingletonLock` / `ProcessSingleton` 锁冲突。
5. TikTok Studio 上传后常见挡路弹窗：
   - `Turn on automatic content checks?`
   - `New editing features added`
   需要先点掉（常见按钮：`Cancel` / `Turn on` / `Got it` / `Skip`）再改文案或找 Post。
6. 页面里不一定总能直接看到 `Post`，有时需要通过远程桌面让用户自己查看最终按钮位置。

## 标准流程

### 1. 起远程桌面
```bash
Xvfb :99 -screen 0 1440x900x24
x11vnc -display :99 -forever -shared -nopw -rfbport 5901
websockify --web /usr/share/novnc/ 6080 localhost:5901
cloudflared tunnel --url http://127.0.0.1:6080 --no-autoupdate
```

给用户的链接格式：
```text
https://<trycloudflare-subdomain>/vnc.html?autoconnect=1&resize=scale
```

### 2. 用持久化 profile 打开 TikTok Studio 上传页
```bash
DISPLAY=:99 /root/.cache/ms-playwright/chromium-1208/chrome-linux64/chrome \
  --no-sandbox \
  --disable-dev-shm-usage \
  --user-data-dir=/tmp/tiktok-manual-profile \
  --no-first-run \
  --no-default-browser-check \
  --disable-sync \
  --new-window 'https://www.tiktok.com/tiktokstudio/upload?from=webapp'
```

### 3. 让用户扫码登录
- 登录页默认会看到：
  - `Use QR code`
  - `Use phone / email / username`
- 指导用户点 `Use QR code`，再用 TikTok App 扫码。

### 4. 自动/半自动验证登录是否成功
成功特征：
- 不再出现 `Log in to TikTok`
- 上传页正文出现：
  - `Select video to upload`
  - `Select video`
  - `Post`
- Playwright 抽查可见 `input[type="file"]` 数量为 1

### 5. 上传视频
优先直接把文件喂给上传 input：
```python
await page.locator('input[type="file"]').first.set_input_files(VIDEO)
```

### 6. 若 `.MOV` 触发通用错误，先 remux 再传
检查文件：
```bash
file -b input.MOV
ffprobe -v error -show_entries format=duration,size:stream=codec_name,codec_type,width,height,avg_frame_rate -of json input.MOV
```

无损 remux：
```bash
ffmpeg -y -i input.MOV -c copy /tmp/tiktok_upload_retry.mp4
```

然后重新上传 `/tmp/tiktok_upload_retry.mp4`。

### 7. 处理常见弹窗
上传成功进入编辑页后，优先清理这些按钮：
- `Cancel`
- `Turn on`
- `Got it`
- `Skip`
- `Close`

经验顺序：
1. 先处理 `Turn on automatic content checks?`
2. 再处理 `New editing features added`
3. 清完后再改 Description / Caption

### 8. 改文案，但默认停在 Post 前
- 对外发布属于高风险外发动作
- 默认做到：
  - 视频已上传
  - 弹窗已清
  - 文案已改
  - 页面停在最终发布前
- 再让用户确认：`可以发`

## Playwright 侧实用检测点
### 登录成功检测
- `page.get_by_text('Log in to TikTok').count() == 0`
- `page.locator('input[type="file"]').count() >= 1`

### 编辑页成功检测
正文包含以下任一组合：
- `Uploaded`
- `Description`
- `Cover`
- `Settings`
- `Post`

### 失败页检测
若正文包含：
- `Something went wrong`
- `Please try again`

则优先怀疑：
- `.MOV` 容器/扩展名兼容性
- 页面临时异常
- 上传过程被弹窗/状态切换打断

## 常见坑
1. **不要并发打开同一 profile**
   - 否则报：
     - `Failed to create .../SingletonLock`
     - `Failed to create a ProcessSingleton`
   - 处理：先 `pkill -f '...tiktok-manual-profile'`，再重开。

2. **不要把“浏览器空白页”当成失败**
   - Browser tool 可能白屏，但远程桌面里的真实 Chromium 是正常的。
   - 此类任务应优先以远程桌面截图/vision 为准。

3. **上传成功不等于可立即看到 Post**
   - 有时按钮被弹窗遮住，或在视口外。
   - 先清弹窗，再让用户远程确认最终按钮。

4. **描述字段自动填写不稳定**
   - 候选选择器：
     - `textarea`
     - `[contenteditable="true"]`
     - `div[contenteditable="plaintext-only"]`
   - 用 `Ctrl+A` + `Delete` + `keyboard.type()` 比 `.fill()` 更稳。

## 验证
### 上传页已就绪
- 远程桌面可见 TikTok Studio 上传页
- 已登录账号头像存在
- 页面有 `Select video`

### 上传成功
- 页面显示文件名，如 `tiktok_upload_retry.mp4`
- 状态有 `Uploaded (...)`
- 右侧手机预览可见视频封面/首帧

### 可交付给用户确认
- 弹窗已清掉
- 文案已修改为目标文本
- 页面停在最终发布前

## 适合沉淀的命令
### 杀掉旧 profile 浏览器
```bash
pkill -f 'chrome-linux64/chrome.*tiktok-manual-profile|chromium.*tiktok-manual-profile' || true
```

### 远程桌面截图核对当前状态
```bash
DISPLAY=:99 import -window root /tmp/tiktok_state.png
```

配合 vision 分析当前是否处于：
- 登录页
- 上传页
- 编辑页
- 通用错误页

## 默认交付策略
- 先做到“可发前一格”
- 不在用户未明确确认前直接点击 `Post`
- 向用户汇报：
  - 已上传
  - 当前文案
  - 是否还存在弹窗
  - 是否已看到 Post 按钮
