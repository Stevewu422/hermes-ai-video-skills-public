<!-- Archived from skill: xiaohongshu-server-qr-login-and-remote-browser; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: xiaohongshu-server-qr-login-and-remote-browser
description: 在无桌面 Linux/VPS 上处理小红书 xhs CLI 二维码登录、真人补验证、以及给用户提供可操作 noVNC 远程浏览器入口的实战流程。
tags: [xiaohongshu, xhs, qrcode, novnc, cloudflared, remote-browser, linux, vps]
version: 1.0
author: Hermes Agent
---

# 小红书服务器端二维码登录 + 远程浏览器观看/控制

## 何时使用

当用户要求：
- 在 Linux / VPS 上登录小红书
- 通过 `xhs login --qrcode` 做扫码登录
- 想“看见流程”或“自己控制远程浏览器”
- 需要确认是否触发了真人补验证 / Captcha

尤其适用于：
- 无本地图形桌面的服务器
- 需要把浏览器画面分享给主人手动操作
- 需要核验 xhs CLI 登录到底卡在哪一步

## 关键结论

1. `xhs CLI 0.6.4` 的 `post` 只支持图片笔记，**不支持视频发布**。
2. `xhs login --qrcode` 在服务器上可以跑，但常见结果不是直接登录成功，而是：
   - 已扫码
   - 已确认登录
   - 随后被小红书风控拦到 `verification_required`
   - 典型报错：`Captcha required: type=120`
3. 终端里输出的是 **ASCII/半块字符二维码**，不是 PNG。直接截图终端有时会变成乱码/方块，用户扫不了。
4. 若用户想“亲自看流程并控制浏览器”，最稳的是：
   - `Xvfb :99`
   - `x11vnc`
   - `websockify --web /usr/share/novnc/ 6080 localhost:5901`
   - `cloudflared tunnel --url http://127.0.0.1:6080`
   - 把 `.../vnc_auto.html` 给用户
5. Quick Tunnel 会失效；**不要复用旧 trycloudflare 地址**，给用户前先重新核验。
6. Xvfb 下直接抓屏常常是黑屏；**不要把黑屏截图误当成“没弹验证页”**。优先以 CLI 日志判断是否触发验证。
7. noVNC 显示“Connected”不等于桌面里真的有浏览器窗口；**Xvfb 可能只是个空桌面**。要用 `xwininfo -root -tree` 验证窗口树，必要时手动启动 Camoufox。
8. 本机可能根本没有系统级 `firefox/chromium`，但 `xhs login --qrcode` 依赖的 Camoufox 运行时通常在：
   - `python3 -m camoufox path`
   - 常见返回：`/root/.cache/camoufox`
   - 可执行文件通常是：`/root/.cache/camoufox/camoufox`

## 标准流程

### A. 启远程桌面基础设施

先检查/启动：

```bash
Xvfb :99 -screen 0 1440x900x24
x11vnc -display :99 -forever -shared -nopw -rfbport 5901
websockify --web /usr/share/novnc/ 6080 localhost:5901
cloudflared tunnel --url http://127.0.0.1:6080 --no-autoupdate
```

核验端口：

```bash
ss -ltnp | grep -E ':(6080|5901)\b'
```

从 cloudflared 日志里拿最新地址：

```bash
grep -o 'https://[^ ]*trycloudflare.com' /tmp/tiktok_cloudflared.log | tail -1
```

用户真正可操作的地址通常是：

```text
https://<随机子域>.trycloudflare.com/vnc_auto.html
```

给用户前必须自己先打开验证一次。

### B. 先确认远程桌面里不是“空桌面”

很多时候 noVNC 只显示 `Connected`，但 `:99` 里其实没有任何浏览器窗口。先检查窗口树：

```bash
DISPLAY=:99 xwininfo -root -tree | sed -n '1,160p'
```

如果只看到 root window、几乎没有正常子窗口，说明桌面是空的。此时不要让用户盲刷 noVNC，先手动起浏览器。

先找 Camoufox 路径：

```bash
python3 -m camoufox path
```

常见可执行文件：

```bash
/root/.cache/camoufox/camoufox
```

手动在远程桌面打开小红书：

```bash
DISPLAY=:99 /root/.cache/camoufox/camoufox --no-remote https://www.xiaohongshu.com \
  >/path/to/camoufox_manual.log 2>&1
```

然后再次验证窗口是否真的出现：

```bash
DISPLAY=:99 xwininfo -root -tree | sed -n '1,160p'
```

如果能看到类似：
- `小红书 - 你的生活兴趣社区 — Camoufox`
- `Firefox`

再让用户刷新 noVNC 页面。

可再抓一张当前桌面图做双重验证：

```bash
DISPLAY=:99 import -window root /tmp/remote_root_after_browser.png
```

### C. 启动小红书二维码登录

在远程桌面对应 DISPLAY 下启动：

```bash
DISPLAY=:99 xhs login --qrcode > /path/to/xhs_manual_live.log 2>&1
```

如果只是为了稳定跑图形界面，也可：

```bash
xvfb-run -a xhs login --qrcode
```

但当你已经固定用了 `:99` 远程桌面，优先直接：

```bash
DISPLAY=:99 xhs login --qrcode
```

### C. 判断登录卡在哪一步

直接看日志，不要猜：

```bash
cat /path/to/xhs_manual_live.log
```

关键状态：

- `Waiting for QR code scan...` → 还没扫
- `Scanned! Waiting for confirmation...` → 已扫，等手机确认
- `Login confirmed!` → 手机端确认完成
- 后面如果继续报：
  - `verification_required`
  - `Captcha required: type=120, uuid=...`
  说明不是脚本坏，而是 **小红书要求额外真人验证**

### D. 给用户“可看、可控”的浏览器入口

直接发：

```text
https://<随机子域>.trycloudflare.com/vnc_auto.html
```

说明：
- 这是 noVNC，可直接鼠标键盘控制
- 不是静态截图
- 用户可以亲自点、亲自看流程

如果用户只要 HTTP 地址，也可以补充：

```text
http://<server-lan-ip>:6080/vnc_auto.html
```

但通常外网用户打不开内网地址，所以默认仍发 trycloudflare 的 HTTPS 地址。

## ASCII 二维码转 PNG（仅当用户必须看二维码图片时）

`xhs login --qrcode` 日志里会打印半块字符二维码。可以把那段字符重新渲染成 PNG：

1. 从日志中截取二维码 block
2. 用等宽字体（如 `DejaVuSansMono.ttf`）渲染
3. 白底黑字导出 PNG
4. 再让用户扫码

注意：
- 这是“退路”，不是首选
- 很多时候直接给用户远程桌面看浏览器更稳
- 旧二维码会过期，截图必须对应**当前会话**

## 验证标准

### 验证远程桌面可用

- 能打开 `.../vnc_auto.html`
- 页面显示 `Connected (encrypted) to <host>:99`

### 验证二维码流程推进

至少看到日志推进：

```text
Scanned! Waiting for confirmation...
Login confirmed!
```

### 验证是否真正登录成功

```bash
xhs whoami
```

若仍报：
- `not_authenticated`
- `No 'a1' cookie found`

说明 cookie 没拿到，登录未完成。

## 常见坑

### 1. Quick Tunnel 地址失效
现象：
- 用户贴回来的 `trycloudflare.com` 地址打开是 Cloudflare 1033

处理：
- 不要继续用旧地址
- 重启/重开 cloudflared
- 从当前日志重新拿最新地址
- 自己先验 `.../vnc_auto.html`

### 2. 把黑屏截图误判成“没弹验证页”
现象：
- `import -window root` 截到的是黑图
- 但日志明确写着 `verification_required`

处理：
- 以日志为主判断
- 告诉用户：验证已触发，但当前虚拟显示抓屏不可靠
- 优先给用户 noVNC 入口亲自查看

### 3. 误以为 xhs CLI 登录成功后就能发视频
结论：
- 不行
- `xhs CLI 0.6.4` 仍不支持视频发布
- 即使登录成功，发视频主线仍应切网页创作后台

### 4. 反复给用户过期二维码
处理：
- 每次新开登录会话后重新生成二维码图
- 明确告诉用户“这是当前会话的新二维码”
- 会话一旦超时，旧图作废

## 推荐对用户的话术

### 当用户要“看流程”

```text
这是可操作远程浏览器入口：
https://<随机子域>.trycloudflare.com/vnc_auto.html

你打开后可以直接鼠标键盘控制远程浏览器，不是静态图。
```

### 当日志显示验证拦截

```text
结论先说：
这次不是没扫上，而是已经扫码、已确认登录，随后被小红书拦到真人补验证。
真实返回是：verification_required / Captcha required: type=120。
```

### 当用户坚持要截图

```text
我可以给你截图，但这条虚拟显示抓屏链路有时会黑屏。
如果截图黑了，不代表没弹验证页；日志才是最终依据。
```

## 当二维码/CLI 方案不顺时：切换到 cookie 文件 + Playwright 发布

这次实测补充了一个更稳的发布闭环：

1. 不再依赖 `xhs whoami` 或浏览器 cookie 自动提取成功
2. 直接从正在运行的 Camoufox profile 里抽取 cookie
3. 写入：

```bash
~/.openclaw/secrets/xiaohongshu.json
```

4. 用 `xiaohongshu-publisher` 的 Playwright 脚本跑：
   - 先 `draft`
   - 再 `--publish`
5. 发布后不要只看脚本输出 `publish_attempted`
6. 再回查创作后台首页/最新笔记区域，确认新标题已经出现

### 关键 cookie 来源

运行中的 Camoufox 常见 profile 库：

```bash
/root/.camoufox/<profile>/cookies.sqlite
```

如果数据库被运行中的浏览器锁住，先复制一份再只读提取：

```bash
cp /root/.camoufox/<profile>/cookies.sqlite /tmp/xhs_cookies.sqlite
```

常用提取键：
- `a1`
- `web_session`
- `webId`
- `websectiga`
- `access-token-creator.xiaohongshu.com`
- `galaxy_creator_session_id`
- `x-user-id-creator.xiaohongshu.com`

提取后写成 JSON 到：

```bash
~/.openclaw/secrets/xiaohongshu.json
```

### 推荐发布顺序

先 draft：

```bash
python3 skills/xiaohongshu-publisher/scripts/xhs-publish-video /path/to/video.mp4 "标题" "正文"
```

看到：

```text
video_draft_ready
```

再 publish：

```bash
python3 skills/xiaohongshu-publisher/scripts/xhs-publish-video /path/to/video.mp4 "标题" "正文" --publish
```

### 发布后验证

不要把下面这一行当成最终成功：

```text
video_publish_attempted
```

必须再用同一套 cookies 打开创作后台，检查“最新笔记”区域是否出现刚发布的标题；这次实测里，这是比拿 post ID 更稳的确认方式。

### 这次新踩到的坑

1. `xhs whoami` 仍可能显示 `not_authenticated`，但直接注入 Playwright cookie 文件照样能进创作后台并发布。
2. `.env.example` 容易被仓库 `.gitignore` 里的 `.env.*` 规则忽略；若要纳入版本控制，需要显式 `git add -f`。
3. 视频脚本最好先做本地文件类型预检查；至少要在本地拦截 `.json` 这类明显非视频输入，避免把平台报错当成上传问题。
4. 当前这条发布链路里，标题出现在“首页 / 最新笔记”区域，就是很有价值的成功信号。

## 额外实战：把远程浏览器直接切到创作后台发布页

当主人明确说“我要看流程”“我要自己控制远程浏览器”“你弹出浏览器给我看”时，不要只停留在 CLI 二维码日志页。更稳的做法是：

1. 确认 noVNC 不是空桌面
2. 手动启动 Camoufox
3. 直接打开：

```bash
DISPLAY=:99 /root/.cache/camoufox/camoufox --no-remote https://creator.xiaohongshu.com/publish/publish?source=official \
  >/path/to/camoufox_manual.log 2>&1
```

4. 让主人刷新：

```text
https://<随机子域>.trycloudflare.com/vnc_auto.html
```

### 这次实测新增结论

1. noVNC 页面显示 `Connected` 不代表桌面里有浏览器；必须用：

```bash
DISPLAY=:99 xwininfo -root -tree | sed -n '1,160p'
```

确认窗口树里真的出现了：
- `小红书创作服务平台 — Camoufox`
- 或 `小红书 - 你的生活兴趣社区 — Camoufox`

2. 创作后台视频发布页一旦已登录，页面上通常会直接出现：
- `上传视频`
- `上传图文`
- `写长文`
- 右上角账号名/头像
- `草稿箱`

这比继续纠结 CLI 登录态更有操作价值。

3. 当前主机缺桌面自动化库时，可临时安装：

```bash
source venv/bin/activate
python3 -m pip install pyautogui python-xlib pyperclip
apt-get update && apt-get install -y xclip
```

4. 小红书创作后台在远程浏览器里上传视频时，常会弹出 Linux/GTK 原生 `File Upload` 对话框。这个对话框最稳的做法不是手点目录，而是：

```text
Ctrl+L → 输入完整路径 → Enter
```

5. 长路径在 GTK 对话框里有机会输错/吞字符；实测可以先建短软链再喂：

```bash
ln -sf /root/.hermes/private_tasks/coco/xhs_upload/sakura.mp4 /root/s.mp4
```

然后在文件框里输入：

```text
/root/s.mp4
```

6. 视频被页面成功接收后，文件框会消失，页面会从“上传视频”入口切到：
- `设置封面`
- `智能推荐封面`
- 标题输入区
- 正文描述输入区

这就是“已进入可发布编辑态”的关键信号。

7. 进入编辑页后，浏览器可能弹出定位权限请求（如 `Allow creator.xiaohongshu.com to access your location?`）。这不是发布错误；实测可直接 `Block`，不影响继续填标题/正文。

### 当用户要亲自控制的推荐话术

```text
远程浏览器已经打开到小红书创作后台。
你现在直接进这个 noVNC 链接，就能自己控制鼠标键盘，不是静态截图。
如果你刷新进去还是空白，我会继续检查 :99 桌面里是否真的有浏览器窗口。
```

## 自动发布失败后的人工可视化接管

当 Playwright / cookie 脚本已经完成上传、填标题正文并点击“发布”，但发布后回查 `https://creator.xiaohongshu.com/new/note-manager` 多次仍找不到新标题时，不要继续盲目重试 headless 发布。

这类失败的典型表现：
- 脚本日志出现 `CLICK_BY_LOCATOR` / `video_publish_attempted`，但 `verified=false`
- 点击后截图仍停留在编辑页，底部红色“发布”按钮仍可见
- 页面没有明显红字报错，也没有跳转到成功/审核中/笔记管理页
- 笔记管理最新列表仍是旧标题

处理顺序：
1. 立刻切到 noVNC 可视浏览器，不再把“已点击按钮”当作发布成功。
2. 打开 `https://creator.xiaohongshu.com/publish/publish?source=official`，确认页面处于“发布笔记 → 上传视频”。
3. 给用户可操作入口前，先做三项验证：
   - `ss -ltnp | grep -E ':(6080|5901)\\b'`
   - `DISPLAY=:99 xwininfo -root -tree | sed -n '1,120p'` 能看到“小红书创作服务平台 — Camoufox”
   - 抓屏并确认不是空桌面/黑屏
4. 让用户或人工在可视页面逐步点击，重点观察是否出现：真人验证、隐藏弹窗、按钮点击被前端拦截、内容/话题/封面校验。
5. 发布后仍必须回查笔记管理页，只有新标题进入最新笔记列表才算成功；拿不到公开链接时如实返回后台可验证信息。

参考本地案例细节见：`references/xhs-headless-publish-click-unverified-20260505.md`。

## 可视发布排查新增要点

当自动发布点击后未成功，打开 noVNC 远程浏览器梳理时，不要只看页面有没有“发布”按钮或“遇到问题”。应同时抓提交接口响应；若 `POST https://edith.xiaohongshu.com/web_api/sns/v2/note` 返回 `result=-9136`、`msg=因违反社区规范禁止发笔记`、`need_retry=false`，说明是小红书平台拒绝发笔记，继续手动/自动点发布都不会成功。此时应让用户在 App/创作中心确认账号限制，或用极短测试内容区分账号级限制与内容触发。详见 `xiaohongshu-cookie-playwright-publish` 的 `references/xhs-publish-community-block-9136.md`。

## 适合沉淀到后续技能的扩展方向

- 小红书网页创作后台手动发布视频
- 小红书 cookie 文件提取 + Playwright 自动发布的独立 skill
- 无头服务器上“用户亲控远程浏览器”的通用入口模板
- 统一的 quick tunnel 健康检查与自动刷新脚本
