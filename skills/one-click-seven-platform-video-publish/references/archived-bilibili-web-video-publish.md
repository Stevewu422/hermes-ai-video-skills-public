<!-- Archived from skill: bilibili-web-video-publish; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: bilibili-web-video-publish
description: 在 Linux/VPS 上通过可视化 Chromium + Playwright 发布 Bilibili 视频：扫码登录、上传视频、补封面、填写标题/简介、提交并回查 BV 链接。
tags: [social-media, bilibili, video-publishing, playwright, novnc]
version: 1.0
author: Hermes Agent
---

# Bilibili 网页端视频发布流程

## 何时使用

当主人要求：
- “发布到 Bilibili / B站”
- “把最后做的视频发 B 站”
- 需要在无桌面 Linux/VPS 上扫码登录 Bilibili 创作中心并完成一次真实投稿

优先使用本流程。适合没有现成 cookie、需要主人扫码登录的场景。

## 关键结论

- **必须准备封面**：Bilibili 投稿页即使视频上传完成，也可能提示“请先上传封面”。不要假设系统会自动取封面。
- **最终验证以稿件管理页为准**：提交后打开 `https://member.bilibili.com/platform/upload-manager/article`，查标题、时间、状态、BV 链接。
- **临时公网 noVNC 用完必须关闭**：扫码/发布完成后 kill cloudflared、websockify、x11vnc、Xvfb，避免浏览器窗口暴露。

## 输入字段

发布前收集或从历史任务恢复：

- `VIDEO_PATH`：本地视频绝对路径
- `TITLE`：标题，B站限制一般 80 字内
- `DESC`：简介/文案
- 可选：分区、标签。默认可让页面自动推荐，或使用“影视 / vlog”等合理分区。

## 标准步骤

### 1. 准备可视化浏览器

```bash
# 启动显示服务
Xvfb :99 -screen 0 1366x900x24 -ac
x11vnc -display :99 -nopw -listen 127.0.0.1 -xkb -forever -shared -rfbport 5900
websockify --web=/usr/share/novnc 6080 127.0.0.1:5900

# 如需给主人扫码，临时暴露 noVNC
cloudflared tunnel --url http://127.0.0.1:6080 --no-autoupdate --logfile /tmp/cloudflared-bili.log --loglevel info
```

入口：

```text
http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale
https://<trycloudflare-domain>/vnc.html?autoconnect=1&resize=scale
```

### 2. 打开 Bilibili 创作中心并扫码

用持久化 profile，保留登录态：

```python
PROFILE = '/root/.cache/bilibili-playwright-profile'
page.goto('https://member.bilibili.com/platform/upload/video/frame')
```

若未登录，页面会出现二维码。把 noVNC 链接给主人，让主人用 Bilibili App 扫码；主人回复“好了”后继续。

### 3. 上传视频并等待上传完成

通过 `input[type=file]` 上传：

```python
page.locator('input[type=file]').first.set_input_files(VIDEO_PATH)
```

等待页面出现：

- `上传完成`
- 标题、分区、标签、简介等表单字段

若页面提示“本地浏览器存在未提交的视频”，优先点 `继续编辑`，避免重复上传。

### 4. 填写标题 / 简介 / 标签

稳妥做法：

- 标题：优先定位 `input[placeholder*=标题]` / `textarea[placeholder*=标题]`；失败时用坐标兜底。
- 简介：优先定位可见 `textarea`；失败时点击简介区域坐标兜底。
- 标签：页面常会自动给推荐标签；确保至少 1-3 个正常标签。

注意：如果简介填不上，不要阻塞发布；但要在汇报里说明。标题、分区、标签、封面是关键。

### 5. 生成并上传封面（关键优化）

如果没有封面，Bilibili 可能拒绝投稿并提示“请先上传封面”。发布前主动生成封面：

```bash
mkdir -p /tmp/bili_cover
ffmpeg -y -ss 00:00:20 -i "$VIDEO_PATH" -frames:v 1 \
  -vf "scale=-1:1200,crop=1600:1200" /tmp/bili_cover/cover_4_3.jpg
ffmpeg -y -ss 00:00:20 -i "$VIDEO_PATH" -frames:v 1 \
  -vf "scale=1600:900" /tmp/bili_cover/cover_16_9.jpg
```

然后点击 `封面设置`，上传两种比例：

- 首页推荐封面（4:3）：`cover_4_3.jpg`
- 个人空间封面（16:9）：`cover_16_9.jpg`

选择器经验：

```python
page.locator('.cover-editor-panel-canvas-empty.ratio_4_3 input[type=file]').first.set_input_files('/tmp/bili_cover/cover_4_3.jpg')
page.locator('.cover-editor-panel-canvas-empty.ratio_16_9 input[type=file]').first.set_input_files('/tmp/bili_cover/cover_16_9.jpg')
page.locator('text=完成').last.click()
```

### 6. 点击立即投稿

```python
page.locator('text=立即投稿').last.click()
```

如果出现弹窗，按实际情况点击：

- `确认`
- `确定`
- `我知道了`
- `暂不考虑`

成功信号：

- `稿件投递成功`
- `查看进度`
- `再投一个`

### 7. 回查 BV 链接

打开稿件管理页：

```text
https://member.bilibili.com/platform/upload-manager/article
```

在页面文本/链接中查标题，并提取对应 BV 链接：

```python
links = page.evaluate("""() => [...document.querySelectorAll('a')]
  .map(a => ({text: (a.innerText || '').trim(), href: a.href}))""")
```

验证字段：

- 标题是否匹配
- 状态是否在 `进行中` / `已通过`
- 时间是否为本次提交时间
- BV 链接是否存在，例如 `https://www.bilibili.com/video/BV.../`

## 清理

发布完成后必须关闭临时暴露：

```bash
pkill -f 'cloudflared.*6080' || true
pkill -f 'websockify.*6080' || true
pkill -f 'x11vnc.*5900' || true
pkill -f 'Xvfb :99' || true
ss -ltnp | grep -E '(:6080|:5900)' || true
```

如果使用 Hermes background process，优先用 `process kill` 按 session_id 关闭。

## 常见坑点

### 1. 点了立即投稿但没成功

症状：仍停留投稿页，底部提示 `请先上传封面`。

处理：打开 `封面设置`，上传 4:3 与 16:9 两张封面后重新提交。

### 2. 有未提交视频

症状：页面提示 `本地浏览器存在1个未提交的视频`。

处理：点 `继续编辑`，不要直接重新上传，避免重复稿件。

### 3. 简介没填进去

症状：页面显示 `0/2000`。

处理：简介通常不是硬性阻塞；可以继续发布，但应优化脚本定位 textarea，并在结果中说明是否成功写入。

### 4. 分区被页面自动改动

封面完成或页面推荐可能把分区从 `影视` 改到 `vlog` 等。提交前若分区对业务重要，需要再次检查/手动改回。

### 5. 远程窗口暴露风险

cloudflared noVNC 链接等同于远程浏览器控制权。只在扫码/发布窗口开启，用完立即关闭。

## 交付模板

```text
主人，Bilibili 已发布提交成功。

- 标题：...
- 状态：稿件投递成功 / 进行中 / 已通过
- BV 链接：https://www.bilibili.com/video/BV.../
- 后台时间：YYYY年MM月DD日 HH:MM:SS
- 视频时长：...

远程浏览器窗口 / VNC / cloudflared 临时公网入口已关闭。
```

## 本次沉淀来源

2026-05-08 实战：

- 视频上传完成后，B站首次拒绝投稿，原因是缺封面。
- 通过 ffmpeg 从视频第 20 秒截帧，生成 4:3 和 16:9 封面后，重新提交成功。
- 最终后台稿件管理页显示：`稿件投递成功`，并拿到 BV 链接。
