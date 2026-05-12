<!-- Archived from skill: douyin-studio-web-upload; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: douyin-studio-web-upload
description: 在 Linux 服务器上通过抖音创作者中心网页端完成稳定的视频上传与发布：远程桌面扫码登录、复用持久化 profile、以可视化窗口为主、用作品管理与 work_list 接口做最终确认。
tags: [douyin, creator-center, upload, web, qr-login, remote-desktop, playwright]
version: 2.0
---

# 抖音网页可视化发帖（优化版稳定流程）

## 何时使用
适用于：
- 主人要从服务器侧处理抖音发帖
- 允许主人使用抖音 App 扫码登录网页端
- 不想再走“黑盒脚本盲冲上传”的脆弱方式
- 希望发布前/发布后都能看到真实页面
- 需要在“前端提示成功”和“后台真实入库”之间做最终核验

不适用于：
- 纯 API 式全自动发帖
- 无法扫码登录的场景

## 先说结论
1. 原有“cookie + headless 一把梭 + 看到前端成功就算完成”的流程不稳。
2. 优化后默认走：网页可视化 + 远程桌面 + 持久化 profile + 主人可监看。
3. headless 脚本只适合做辅助推进、探测卡点、轮询确认；不再作为唯一发布通道。
4. 最终成功必须满足两层：
   - 前端层：确实点到了发布，页面出现受理信号
   - 后台层：作品管理页或 `work_list` 接口里真实出现新作品
5. 如果主人明确说“开始上传”“你开始上传和发布”“重新发一个”，可直接执行发布，不必再次逐次确认。

## 原有流程的问题
### 问题 1：盲信轻量 cookie / storage_state
现象：
- cookie 检查通过
- 但上传页仍像没登录
- 或主人在远程桌面里已登录，headless 会话却还在登录页

根因：
- 登录态没有真正落到自动化复用的那份持久化 profile
- 真实浏览器会话与导出的 cookie/state 不是同一份

结论：
- 不再把轻量 cookie 当唯一可信登录态
- 必须优先复用真实已登录持久化 profile

### 问题 2：把 headless 长跑脚本当唯一主流程
现象：
- 能上传到编辑页
- 但在“发布”按钮、浮层、封面提示、页面阻塞上容易误判
- 有时还会 `Target crashed`

根因：
- 抖音发布页是富交互页面
- 只靠无头脚本，很难稳定覆盖所有前端状态

结论：
- 主流程改为可视化窗口
- headless 退到辅助角色

### 问题 3：把 `EDITOR_READY` 或前端“发布成功 100%”误当最终成功
现象：
- 日志有 `EDITOR_READY`
- 甚至页面出现 `发布成功` / `100%` / `上传成功`
- 但作品管理页或 `work_list` 接口短时间还看不到新作品

根因：
- 前端受理成功 != 后台最终入库成功
- 抖音后台存在列表同步延迟

结论：
- 不能只看页面提示
- 必须回查作品管理页和 `work_list`

## 优化后的标准流程

### 1. 起远程桌面
```bash
Xvfb :99 -screen 0 1440x900x24
x11vnc -display :99 -forever -shared -nopw -rfbport 5901
websockify --web /usr/share/novnc/ 6080 localhost:5901
cloudflared tunnel --url http://127.0.0.1:6080 --no-autoupdate
```

给主人监看入口：
```text
https://<random>.trycloudflare.com/vnc.html?autoconnect=1&resize=scale
```

### 2. 用持久化 profile 打开抖音上传页
推荐：
- 上传页：`https://creator.douyin.com/creator-micro/content/upload`
- profile：`/tmp/douyin-manual-profile`

示例：
```bash
DISPLAY=:99 /root/.cache/ms-playwright/chromium-1208/chrome-linux64/chrome \
  --no-sandbox \
  --disable-dev-shm-usage \
  --user-data-dir=/tmp/douyin-manual-profile \
  --no-first-run \
  --no-default-browser-check \
  --disable-sync \
  --new-window 'https://creator.douyin.com/creator-micro/content/upload'
```

### 3. 让主人在“同一份 profile”的远程窗口里扫码登录
原则：
- 必须在后续自动化真正复用的浏览器窗口里扫码
- 不要先在别的临时窗口登录，再指望自动化接手
- 若出现“身份验证”，由主人手动完成

验证点：
- 不再显示“扫码登录 / 手机号登录 / 登录/注册”
- 页面能进入上传页或创作者中心后台

### 4. 确认本次真正要发的素材
如果主人补发了新视频并说“素材用这个素材”，不要沿用上一次文件。

先重新扫描最新 Telegram 缓存：
```bash
python - <<'PY'
from pathlib import Path
cands=[]
for f in Path('/root/.hermes/cache/video').rglob('*'):
    if f.is_file() and f.suffix.lower() in {'.mp4','.mov','.mkv','.webm'}:
        st=f.stat(); cands.append((st.st_mtime, st.st_size, str(f)))
for mtime,size,path in sorted(cands, reverse=True)[:10]:
    print(int(mtime), size, path)
PY
```

### 5. 做格式快检
```bash
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,codec_type,width,height,avg_frame_rate \
  -of json /path/to/video
```

优先：
- `.mp4`
- H.264 + AAC
- 常规竖版/横版分辨率

如果是 `.MOV` 或兼容性可疑：
```bash
ffmpeg -y -i /path/to/input.MOV -c copy /tmp/douyin_upload_retry.mp4
```

### 6. 从上传入口开始，不从“作品管理页”硬跳逻辑
如果前台截图里看到：
- 左侧红色 `高清发布`
- 下拉菜单里的 `发布视频`

则当前明确上传入口就是：
- 先点 `高清发布`
- 再点 `发布视频`

更通用的做法：
- 直接打开上传页 URL
- 或在作品管理页通过 `高清发布 -> 发布视频` 进入

### 7. 进入编辑页后，先看真实页面，再填文案
编辑页常见信号：
- `作品描述`
- `设置封面`
- `重新上传`
- 右侧预览视频区
- 页面上存在可点击的 `发布` 按钮

注意：
- 抖音这里实际通常是“作品描述”字段，不必执着区分标题/描述两个独立输入框
- 主人给的简短标题/内容，可直接填进该描述区

### 8. 处理拦截项，但不要误判
常见非致命项：
- `视频预览功能` 提示
- `我知道了` 引导弹窗
- `横/竖双封面缺失` 提示
- `预览转码中，请稍后`

关键经验：
- `预览转码中，请稍后` 不一定阻止发布
- 页面若明确写 `转码过程中也可以发布作品`，可以继续

### 9. 点击发布后，不要立即判定成功或失败
点击发布后可能出现几类页面：

情况 A：
- URL 还停在：
  `content/post/video?enter_from=publish_page`
- 页面出现：
  - `上传成功`
  - `正在发布`
  - `发布成功`
  - `100%`

情况 B：
- URL 跳到：
  `content/manage?enter_from=publish`
- 页面正文出现：
  - `发布成功`
  - `上传成功`
  - `作品上传中，请勿关闭页面`

这两种都只能说明：
- 前端已经受理
- 不能直接当“最终成功”

### 10. 最终确认：必须回查后台列表
最终确认必须至少满足其一：
- 作品管理页出现目标标题、发布时间、状态 `已发布`
- `work_list` 接口出现新条目

接口：
```text
https://creator.douyin.com/janus/douyin/creator/pc/work_list?status=<status>&count=12&max_cursor=0&scene=star_atlas&device_platform=android&aid=1128
```

实测可查状态：
- `status=0`
- `status=1`
- `status=4`

可提取字段：
- `aweme_id`
- `item_id`
- `desc`
- `item_title`
- `create_time`

直链：
```text
https://www.douyin.com/video/<aweme_id>
```

### 11. 如果主人要求“你监看可视化，我来盯”
推荐做法：
1. 保持浏览器窗口不要立刻关闭
2. 让 noVNC 页面持续可访问
3. 另起独立轮询进程，持续查：
   - 作品管理页
   - `work_list` 接口
4. 轮询确认到真实新条目后，再回主人：
   - aweme_id
   - item_id
   - 直链

## 常见坑点

### 坑 1：看起来登录成功，但自动化还是未登录
处理：
- 先判断是不是登录态没落到持久化 profile
- 再验证同一份 profile 打开上传页后是否真的不再出现登录页

### 坑 2：`EDITOR_READY` 不等于成功发布
处理：
- `EDITOR_READY` 只代表已进编辑页
- 还必须确认 `CLICKED_PUBLISH`
- 最终还要回查后台列表

### 坑 3：出现 `Target crashed` 或黑屏截图
处理：
- 黑屏截图不能作为结果依据
- 应回到可视化窗口继续看真实页面
- 重新核对当前 profile 对应的实际后台页面

### 坑 4：前端显示成功，但后台列表没立刻出现
处理：
- 标记为“前端已受理，后台待确认”
- 继续轮询作品管理页和 `work_list`
- 不要立刻向主人报最终成功

### 坑 6：已真实入库但脚本仍报 `submitted`
现象：
- 发布脚本返回 `clicked_publish=true`、`frontend_signal_url` 指向作品管理页，但 `link/aweme_id` 为空
- 作品管理页总数已增加，`work_list` 最新条目出现新作品
- 条目的 `desc` / `item_title` 可能为空（例如文案填充失败或抖音没有把描述写入接口字段），导致按标题匹配不到

处理：
- **不要立即重发**，先用 `work_list` 对比基线，按 `create_time`、`duration`、作品总数、最新 `aweme_id` 判断是否已经成功入库
- 若最新条目时间正好在本次发布窗口内、视频时长匹配、状态非删除/非私密/非违规，可判定为成功，并返回：
  - `https://www.douyin.com/video/<aweme_id>`
  - `aweme_id` / `item_id`
- 若需要避免重复发布，优先记录本次发布前后的作品列表基线；只有确认没有新增再考虑重跑

## 验证
### 登录成功
- 上传页不再显示扫码登录
- 创作者中心页内可见 `高清发布` / `作品管理`

### 上传成功
- 编辑页出现视频预览/封面区/作品描述区
- 页面能看到 `发布` 按钮

### 前端已受理
- 已出现 `CLICKED_PUBLISH`
- 页面出现 `上传成功` / `发布成功` / `100%` / `正在发布`

### 后台最终成功
- 作品管理页出现新条目
- `work_list` 里能查到新 `aweme_id`
- 能拼出直链并返回给主人

## 推荐默认执行策略
后续主人说“按这个流程发抖音”时，默认：
1. 起远程桌面
2. 给 noVNC + cloudflared 链接
3. 在持久化 profile 里扫码登录
4. 重新确认这次真正要发的视频素材
5. 做格式快检，必要时转 `.mp4`
6. 用可视化窗口推进到编辑页
7. 按主人要求直接发布
8. 发布后继续查作品管理页 + `work_list`
9. 只有拿到真实新条目后，才回 aweme_id / 直链

## 成功标准
1. 主人能在远程桌面里看到真实抖音后台
2. 视频进入编辑页并填好文案
3. 发布按钮被真实点击
4. 页面出现前端受理信号
5. 作品管理页 / `work_list` 里出现新条目
6. 可返回 `aweme_id` / `item_id` / 直链

---
参考：将 TikTok Studio 网页直传的可视化方案迁移到抖音创作者中心发帖流程，并结合本次多轮实测做稳定化修正
