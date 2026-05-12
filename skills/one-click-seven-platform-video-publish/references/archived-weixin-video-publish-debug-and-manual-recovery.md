<!-- Archived from skill: weixin-video-publish-debug-and-manual-recovery; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: weixin-video-publish-debug-and-manual-recovery
description: 在 Linux/VPS 上排查微信视频号自动发布卡点，并用远程可视浏览器接管完成上传/发布；适用于 auto-weixin-video 的 publish.py 已启动但流程卡住、误弹文件选择器或停在声明勾选阶段。
---

# 微信视频号发布卡点排查与人工接管

## 何时使用
当主人要求把视频发到微信视频号，且出现以下任一情况：
- `auto-weixin-video/scripts/publish.py` 已启动，但长时间不返回成功
- 日志显示已到 `[2/7] 上传视频文件...` 或 `[7/7] 准备发布... 勾选声明...` 后卡住/被终止
- 用户发来的截图显示的是 `channels.weixin.qq.com/platform/post/create`，但页面中央仍是空的 `+` 上传框
- 自动化流程误弹出 Linux 文件选择器，而没有真正把视频挂到视频号发布页

## 核心结论
1. `publish.py` 打印“上传视频文件/填写标题和话题”不等于网页上真的已经把文件选进去了。
2. 如果截图里仍然是空白上传框，说明**视频尚未真正上传**，下一步不是等，而是重新选择文件。
3. 在 VPS 上最稳的兜底方式是：
   - 保留 Xvfb + x11vnc + noVNC + cloudflared 的远程可视桌面
   - 让主人直接看浏览器页面卡点
   - 必要时人工点上传框并选服务器上的目标 mp4
4. 微信视频号发布页常见卡点不是上传本身，而是：
   - 文件选择器弹错目录
   - 真实文件未被选入
   - 最后“声明/勾选”步骤卡住

## 典型运行环境
优先确认这些进程还活着：
- `Xvfb :99`
- `x11vnc -display :99 -rfbport 5901`
- `websockify --web /usr/share/novnc/ 6080 localhost:5901`
- `cloudflared tunnel --url http://127.0.0.1:6080`

检查命令：
```bash
ss -ltnp | grep -E ':6080|:5901'
process list
```

## 先查发布进程状态
如果是 Hermes 里开的后台任务，先看：
- 进程是否还在 running
- `output_preview` / `log` 到了哪一步

常见成功到一半的日志：
```text
[1/7] 打开视频号创作者中心...
[2/7] 上传视频文件...
[3/7] 填写标题和话题...
[6/7] 等待视频上传完成...
视频上传完成
[7/7] 准备发布...
勾选声明...
```

如果最终是：
- `Terminated`
- 或者长时间不结束
说明需要人工接管看页面实际状态。

## 如何判断当前网页真实状态
### A. 如果截图/远程画面显示：
- URL: `channels.weixin.qq.com/platform/post/create`
- 左侧是“视频 / 图文 / 音乐 / 音频 / 草稿箱”
- 中央还是一个带 `+` 的空白虚线上传框

结论：
- 这是**微信视频号发布页**
- 但**视频还没有真正上传**
- 不要误判为“只差发布按钮”

下一步：
- 直接点击中央 `+` 上传框
- 在文件选择器里手动选服务器上的视频文件

### B. 如果已经看到：
- 视频缩略图/封面
- 上传进度条或“上传完成”
- 标题/话题已填入

说明视频已挂上去，可以继续往：
- 声明勾选
- 发布按钮
- 定时/合集等设置
推进。

## 文件选择器误弹时的人工恢复
如果打开的是 Linux 文件选择器，而不是自动继续上传：

### 目标目录
常见本地视频目录：
```text
/root/.hermes/private_tasks/coco/jimeng_storyboard_out
```

### 典型目标文件
例如：
```text
/root/.hermes/private_tasks/coco/jimeng_storyboard_out/replace_me_day_full_1to8_qwen_male_titled_20260416.mp4
```

### 恢复步骤
1. 在文件选择窗口进入：
   - `root` → `.hermes` → `private_tasks` → `coco` → `jimeng_storyboard_out`
2. 选中目标 `.mp4`
3. 点击 `Open`
4. 回到网页确认是否出现：
   - 视频卡片 / 缩略图
   - 上传进度
   - 上传完成信号

## 给主人的可视入口
如果已有 cloudflared + noVNC，直接发：
```text
https://<trycloudflare-domain>/vnc.html?autoconnect=1&resize=scale
```

经验：
- 旧的 trycloudflare 链接通常还能用，但不要把“旧链接仍可访问”当长期保证
- 如果主人说“我来帮你看”，优先发这个链接并让主人回报：
  - 卡在哪里
  - 现在该点哪个按钮

## 处理多个重复 publish.py 进程
如果你看到多个：
- `xvfb-run -a python3 ... publish.py ...`

要先区分：
- 哪个是旧的挂起任务
- 哪个是最新重跑任务

原则：
1. 不要盲目同时保留多个发布任务长期并发
2. 先看最新进程的 pid / started_at / output_preview
3. 如果旧进程已经明显卡死或被新任务替代，再清理旧任务

## 成功判定
不要只看脚本开跑。
至少满足其一再回主人“发好了”：
1. 日志明确出现：
   - `视频上传完成`
   - `✅ 视频发布成功！`
2. 或者远程页面可见：
   - 已上传完成
   - 发布按钮已点
   - 出现发布成功/回到内容列表

如果只到“上传完成”“勾选声明”但被终止：
- 应回报“已上传并填好，卡在发布前最后一步”，不要谎报成功。

## 发布后取视频链接（不要遗漏）
发布成功后，如果主人要“视频链接”，不要把“已发表”当成交付完成。必须继续进入内容管理/作品列表，找到刚发布作品并复制可分享链接/作品链接。

**重要：链接交付是第二个完成门槛。** 只要还没把链接发给主人，就不要主动关闭发布用浏览器、Xvfb、x11vnc、websockify、cloudflared；否则可能丢临时登录态，导致必须让主人再次扫码。

推荐顺序：
1. **先不要关闭远程桌面和浏览器会话**：保留 `Xvfb + x11vnc + websockify + cloudflared`，直到链接已拿到并交付；否则发布用的临时登录态可能丢失，只能重新扫码。
2. 发布后直接在同一浏览器进入：
   ```text
   https://channels.weixin.qq.com/platform/post/list
   ```
3. 用短标题/发布时间定位最新作品，例如本次标题为 `AI下的新型公司架构`。
4. 在作品列表或详情页查找“分享 / 复制链接 / 获取链接 / 更多”入口；能复制链接后立即回传给主人。
5. 拿到链接后再关闭公网 noVNC/cloudflared 暴露。
6. 如果已经清理浏览器导致跳回 `channels.weixin.qq.com/login.html`：
   - 直接说明“需要再次扫码才能取链接”，不要假装已有链接
   - 重新打开 noVNC 给用户扫码
   - 扫码后再进作品列表取链接

自动化注意：
- 旧 cookie 文件可能没有在人工扫码后自动更新；发布成功不代表 cookie 可复用。
- 用 Playwright 等脚本等待登录时，`locator("body")` 可能因多个 body/iframe 触发 strict mode violation；状态检测应改用 `page.locator('body').first()`、`page.content()` 或 URL/关键元素判断。
- 如果要长期复用，应在扫码后显式调用 `context.storage_state(path=...)` 保存登录态；不要只依赖发布脚本已有 cookie。
- 进入 `https://channels.weixin.qq.com/platform/post/list` 后，微信可能重定向到 `https://channels.weixin.qq.com/platform` 首页；首页“最近视频”也能看到最新作品和“分享”操作，不要误判为失败。
- DOM 里常有隐藏模板节点，`get_by_text('分享').first()`、`get_by_text('复制视频链接').first()` 可能点到不可见元素。遇到 `element is not visible` 时，改用截图/vision 定位可见按钮，再用 xdotool/坐标点击。
- 点击分享后必须截图确认弹窗是否真的出现；如果没有看到浮层或 `复制视频链接`，说明按钮没点中，不要继续操作隐藏 DOM。

详见：
- `references/post-publish-link-retrieval.md`
- `references/smart-publisher-login-wait.md`：方案 B / Playwright 智能发布器等待扫码时，不要刷新二维码页的修复模式。
- `references/final-submit-verification-20260506.md`：点击发表后“日志与字段截图冲突”时，如何以发布后列表页核验是否已提交，并如何谨慎汇报。

## 给主人的短汇报模板
当主人问“微信视频发帖子有没有更智能方式 / 有没有 API / 能不能自动发”时，先区分两类方案：

1. **官方视频号助手 API**：官方文档存在“视频号助手 API”，但截至本 skill 沉淀时，公开接口主要覆盖直播记录、直播预约、视频号账号信息、橱窗/商品/留资/电商数据等；未确认存在稳定公开的“上传并发布视频号作品”官方 API。不要把网上所谓“视频号代发布 API”直接当官方能力。
2. **第三方/逆向代发布 API**：多数属于 cookie 托管、网页逆向、RPA 封装或灰色接口。涉及账号登录态泄露、风控、接口随时失效、失败不可诊断等风险；除非主人明确要求且使用隔离小号测试，否则不建议用于主账号。
3. **推荐方向**：把网页发布流程升级成“智能浏览器发布器”，而不是追求非官方发帖 API。核心是 Playwright + 持久化 Chrome profile + 状态机 + 截图证据 + noVNC 兜底。

建议智能发布器状态机：
- 检查是否登录；未登录则打开 noVNC 给扫码，不继续盲跑
- 进入 `https://channels.weixin.qq.com/platform/post/create`
- 上传本地 mp4，并验证页面出现视频预览/删除按钮，不能只信脚本日志
- 填“视频描述”、填“短标题”、填话题
- 检查上传进度完成、声明勾选完成、发布按钮可点
- 点击发布后进入作品列表/首页最近视频，定位最新作品并复制链接
- 每个关键节点截图；卡住时回报具体步骤并保留远程浏览器供人工接管

对主人汇报时的推荐结论：
```text
主人，更智能的安全方案是智能化“视频号助手网页发布流程”：持久化浏览器登录态 + 自动上传/填文案/发布/取链接 + 截图验证 + noVNC 兜底。暂不建议接所谓第三方视频号发帖 API，主账号风险高。
```

## 方案 B：智能浏览器发布器（推荐升级方向）
当主人要求“更智能的方式”或“尝试方案B”时，不要去找第三方灰色代发 API；优先把视频号助手网页发布流程升级为 Playwright 状态机。

### 已验证结论
1. 微信官方“视频号助手 API”文档目前可见能力偏直播记录、预约、账号信息、橱窗/商品/留资/电商数据等；未确认有稳定公开的“直接上传并发布视频号作品”官方 API。
2. 网上所谓“视频号代发布 API / 一键发布接口”多半是第三方封装、逆向、托管 cookie 或 RPA；主账号不建议交给这类服务。
3. 更安全可控的智能方案是：**Playwright + 持久化浏览器 profile/storage_state + 页面状态识别 + 截图证据 + noVNC 人工兜底**。

### 本机脚本入口
本次会话细节已存入 `references/smart-browser-publisher-20260506.md`。

本机已落地一个智能发布器雏形：
```bash
/root/.hermes/scripts/weixin_video_smart_publisher.py
```
主要能力：
- `--mode check-login`：打开 `channels.weixin.qq.com/platform/post/create` 并识别登录态/发布页状态
- `--wait-login-timeout N`：扫码后轮询登录成功并保存 storage_state
- `--mode publish`：上传 mp4、填写描述、填写短标题、可选等待上传完成
- 默认**不点击发布**；只有显式加 `--click-publish` 才会真正外发
- 每轮自动写截图与 JSON report 到 `--outdir`
- `--keep-open` 可保留浏览器供 noVNC 接管

### 典型检查登录态
```bash
python3 /root/.hermes/scripts/weixin_video_smart_publisher.py \
  --mode check-login \
  --headless \
  --outdir /tmp/weixin_smart_publish_check
```
若返回 `state=need_login` 且 URL 为 `https://channels.weixin.qq.com/login.html`，说明 cookie 已失效，需要开远程浏览器扫码。

### 开远程浏览器扫码并保存新登录态
```bash
pkill -f 'Xvfb :99|x11vnc.*:99|websockify.*6080|cloudflared tunnel --url http://127.0.0.1:6080' || true
Xvfb :99 -screen 0 1365x900x24 -ac &
x11vnc -display :99 -rfbport 5901 -forever -shared -nopw -quiet &
websockify --web /usr/share/novnc/ 6080 localhost:5901 &
cloudflared tunnel --no-autoupdate --url http://127.0.0.1:6080 2>&1 | tee /tmp/weixin_cloudflared_live.log &
```
取 noVNC 链接：
```bash
python3 - <<'PY'
import re
text=open('/tmp/weixin_cloudflared_live.log').read()
m=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com', text)
print(m.group(0) + '/vnc.html?autoconnect=1&resize=scale' if m else 'NO_URL')
PY
```
启动登录等待器：
```bash
DISPLAY=:99 python3 /root/.hermes/scripts/weixin_video_smart_publisher.py \
  --mode check-login \
  --persistent-profile /tmp/weixin_video_smart_profile \
  --cookie /root/.agents/skills/auto-weixin-video/cookies/weixin_video.json \
  --wait-login-timeout 1800 \
  --keep-open \
  --outdir /tmp/weixin_smart_publish_login
```
如果远程桌面显示微信视频号助手二维码，让主人扫码确认；脚本检测成功后会保存新 cookie/storage_state。

### 发布命令模板（先不外发）
```bash
DISPLAY=:99 python3 /root/.hermes/scripts/weixin_video_smart_publisher.py \
  --mode publish \
  --persistent-profile /tmp/weixin_video_smart_profile \
  --cookie /root/.agents/skills/auto-weixin-video/cookies/weixin_video.json \
  --video /abs/path/to/video.mp4 \
  --title '短标题' \
  --description '视频描述正文' \
  --wait-upload \
  --keep-open \
  --outdir /tmp/weixin_smart_publish_run
```
确认截图无误后才追加 `--click-publish` 真正发布。发布成功后继续进作品列表取链接；链接交付前不要关闭远程桌面和浏览器。

### 方案 B 坑点
- `storage_state` 可能过期；先跑 `check-login`，不要假设 cookie 可用。
- headless 检查能发现登录失效，但扫码必须 headed + Xvfb/noVNC。
- 外发动作必须先草稿/截图确认；脚本默认不点发布是正确安全默认。
- 文字规则沿用主人偏好：正文放“视频描述”，标题放“短标题”。
- 微信 DOM 常变，定位失败时不要硬点隐藏元素；保留截图和 noVNC 让主人/人工接管。

## 给主人的短汇报模板
### 还没真上传成功时
```text
主人，当前不是发布成功页，而是视频号发布页的空上传状态。说明视频还没真正挂上去。下一步需要点中间“+”并手动选择服务器上的 mp4。
```

### 已上传但卡发布时
```text
主人，视频已经上传并填好标题/话题了，现在卡在最后的声明勾选/发布步骤。我已把远程浏览器打开，你可以直接看卡点。
```

### 真正成功时
```text
主人，视频号这条已经发好了。上传、标题、话题、发布都走完了。
```

## 本次实战沉淀
1. `publish.py` 的阶段日志可能比真实网页状态更乐观，必须用远程页面或截图复核。
2. 如果主人发来的截图仍是空白上传框，说明文件尚未选入，重点应转向文件选择器，不是继续干等。
3. 服务器上的视频文件路径要提前告诉主人，便于其在 noVNC 文件选择器里快速定位。
4. 主人参与接管时，优先给“远程浏览器链接 + 明确文件路径 + 下一步点击说明”，效率最高。
5. 新增重要结论：`auto-weixin-video/scripts/publish.py` 默认只支持：
   - 上传视频
   - 填写 `title`
   - 添加 `tags`
   - 填短标题
   它**不支持单独的长 `description` 参数**。如果主人明确要求“填写视频描述”，不要误以为现成脚本已经会做；应：
   - 先读 `publish.py` 确认参数与实现
   - 若要自动化长期复用，优先补脚本支持 `--description`
   - 若当下要快，改走远程可视浏览器人工粘贴描述
6. 新增重要结论：首轮直接跑 `python publish.py ...` 可能报：
   - `Missing X server or $DISPLAY`
   这时应改用：
   - `xvfb-run -a python3 .../publish.py ...`
   否则 Playwright 根本起不来。
7. 新增重要结论：即使日志已出现：
   - `[6/7] 等待视频上传完成...`
   - `视频上传完成`
   也不代表已经发出；实战里仍可能在：
   - `[7/7] 准备发布...`
   - `勾选声明...`
   后被 `Terminated`
   所以回报时必须区分：
   - 已上传完成
   - 已真正发布成功
8. 新增重要结论：在 :99 远程桌面里可先用：
   - `xdotool search --onlyvisible --name '视频号助手|微信|Chrome|Chromium'`
   - `xdotool getwindowname <id>`
   辅助识别哪个 Chrome 窗口是视频号页面。
   但该桌面管理器**可能不支持 `_NET_ACTIVE_WINDOW`**，出现：
   - `Your windowmanager claims not to support `_NET_ACTIVE_WINDOW``
   时，不要依赖“窗口激活成功”这一前提；优先继续用 noVNC 让主人人工接管，或改用更稳的浏览器内自动化。
9. 新增重要结论：如果自动发布因 Cookie 失效跳到 `channels.weixin.qq.com/login.html`，先开 Xvfb + x11vnc + websockify + cloudflared 给主人扫码；扫码后确认已进入 `channels.weixin.qq.com/platform/post/create`，并看到左侧“视频号·助手”和发布表单，才继续上传。
   - **不要在等待扫码期间循环 `page.goto()` 或刷新登录页**：这会导致二维码反复刷新/失效，用户刚扫码也可能被打断。等待登录时应只轮询当前页面 URL/DOM；只有检测到 URL 已离开 `login.html` 或出现后台/发布页元素后，才跳转到发布页并保存 `storage_state`。
   - 若已发生刷新问题，立即杀掉旧等待进程，修脚本为“不刷新等待”，重新给用户稳定二维码。
10. 新增重要结论：文件选择器里直接输入完整 mp4 路径后，可能不会立刻选中文件；必须复核文件选择器是否关闭、页面是否出现视频预览和“删除”按钮。若仍停在文件选择器，继续点右下角 `Open` 或让主人人工确认。视频预览出现后，才算“视频已选入”。
11. 新增重要结论：主人要求“文字内容放到视频描述里面，短标题里面放标题”。微信视频号页面里：
   - 正文/长文案粘贴到右侧上方“视频描述”大输入框（占位符 `添加描述` 消失才算成功）
   - “短标题”字段只填视频标题，例如 `AI下的新型公司架构`
   - 不要把长正文误填到短标题，也不要把标题误当描述完成
   - 如果主人截图标注“这里放内容”，通常指“视频描述”框，要按截图定位后粘贴正文
12. 新增重要结论：在 noVNC 远程桌面用坐标/剪贴板粘贴时，每次粘贴后都要截图/视觉复核：
   - 描述框应显示正文首行，不再显示 `添加描述`
   - 短标题框应显示标题，不再显示 `概括视频主要内容，字数建议6-16个字符`
   - 若页面滚动导致字段不可见，先滚动到对应字段再写，不要凭旧坐标盲点
