<!-- Archived from skill: five-platform-video-publish; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: five-platform-video-publish
description: 在当前服务器上一键把同一条视频发布到抖音、TikTok、小红书、Instagram、YouTube，并按平台返回状态、标题、发布时间和直链。适用于主人说“视频一键发布”“全平台发布”“把最后那个视频都发出去”。
---

# 五平台视频一键发布

> 说明：该 skill 已是历史入口说明。当前统一产品定义已演进为“one-click-seven-platform-video-publish（一键7发）”。后续优先加载新 skill；本 skill 仅保留兼容背景与平台细节。

## 何时使用
当主人要把同一个视频一次性发到以下平台时：
- 抖音
- TikTok
- 小红书
- Instagram
- YouTube

默认标题/描述可相同；结果汇报必须带每个平台的：
1. 平台名字
2. 发布标题
3. 发布时间
4. http 链接

## 当前本机统一入口
主入口脚本：
`/root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py`

README：
`/root/.hermes/private_tasks/coco/multi_publish/README.md`

基础用法：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '日本的樱花开了' \
  --description '日本的樱花开了' \
  --privacy public
```

预检：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --dry-run
```

## 平台链路

### 1. 抖音
入口：
`/root/.hermes/private_tasks/coco/multi_publish/publish_douyin.py`

关键依赖：
- 持久化 profile：`/tmp/douyin-manual-profile`
- 可视化环境：`DISPLAY=:99`
- 已登录创作者中心

关键经验：
- 必须带 `DISPLAY=:99`，否则 Playwright headed browser 会报 `Missing X server or $DISPLAY`
- 如果之前为了人工查看/多窗口隔离而常驻开着抖音 Chromium（同样指向 `/tmp/douyin-manual-profile`），自动发布时会直接报：
  - `Failed to create a ProcessSingleton for your profile directory`
  - `SingletonLock: File exists`
- 这不代表登录失效，而是 **profile 正被旧浏览器实例占用**；应先只关闭占用该 profile 的 Chromium 进程，再重跑发布器，不要直接删 profile
- 成功判定不能只看前端提示，必须再查 `work_list`
- 目标字段：`aweme_id`、`item_id`、`share_url`
- 公开链接可拼：
  `https://www.douyin.com/video/<aweme_id>`
- 若补跑后只拿到：
  - `status=submitted`
  - `clicked_publish=true`
  - `frontend_signal_url=https://creator.douyin.com/creator-micro/content/manage?...`
  但还没抓到 `aweme_id/share_url`，应明确回报“已提交、待回查直链”，不要误报完全成功

### 2. TikTok
入口：
`/root/.hermes/private_tasks/coco/multi_publish/publish_tiktok.py`

关键依赖：
- 持久化 profile：`/tmp/tiktok-manual-profile`
- 可视化环境：`DISPLAY=:99`
- 已登录 TikTok Studio

关键经验：
- 常会先落到“`A video you were editing wasn’t saved. Continue editing?`”页面
- 先处理 `Continue / Discard` 分支，再决定是否重新上传
- 如果之前手工开着 TikTok Studio 浏览器，并复用同一个 `/tmp/tiktok-manual-profile`，自动发布也会报：
  - `Failed to create a ProcessSingleton for your profile directory`
  - `SingletonLock: File exists`
- 处理方式同抖音：先只关闭占用该 profile 的 Chromium，再重跑，不要删 profile
- Post 后会跳到：
  `https://www.tiktok.com/tiktokstudio/content`
- 可从内容列表抓到：
  - 标题
  - `Content under review`
  - `Only me / Everyone`
  - 作品链接 `/@user/video/...`
- 实战补充：自动发布成功后，TikTok 这条链路常见结果是：
  - `review_state = under_review`
  - `privacy = Only me`
  这属于“已成功创建内容，但仍在审核/当前不是公开可见”，汇报时必须单列，不要把它当成“Everyone 已公开”
- 新增实测：即使统一入口传了 `--privacy public`，TikTok 当前脚本也可能最终落成 `Only me`。因此发布完成后必须回读内容列表里的真实隐私值；若仍是 `Only me`，要明确回报“已发布/有链接，但当前非公开”，不要误报 public。
### 3. 小红书
复用：
`/root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video`

关键依赖：
- cookie：`/root/.openclaw/secrets/xiaohongshu.json`

关键经验：
- 当前稳定确认方式是创作后台“最新笔记”回查
- 公网公开直链不一定能稳定从当前网络/IP 抽出
- 若外网浏览器出现 `安全限制 / IP存在风险 / 300012`，不要伪造公开链接
- 可以报：已发布成功，后台回查已看到标题；公开直链暂未提取成功

### 4. Instagram
不要只用 `instagram-publish-local` 默认链路盲跑。

稳定做法：
- 先用 ffmpeg 转成更稳的 IG 兼容版本
- 再起本地 http.server + cloudflared
- 必须等待公开 URL 真正可访问后，再提交给 Meta
- 然后走：container -> poll -> media_publish -> permalink

关键坑点：
- 旧的 `instagram-publish-local` 曾有脚本路径 bug 和 `cd` 后相对路径漂移问题
- 如果 cloudflared 链接刚拿到就立即提交，Meta 可能抓不到文件，报 `2207076`
- 真正稳定的方法是：先验证公开 URL 可访问，再提交

成功判定：
- `status_code = FINISHED`
- `media.permalink` 返回 `https://www.instagram.com/reel/...`

### 5. YouTube
复用：
`/root/.agents/skills/youtube-publisher/scripts/youtube-upload.ts`

关键经验：
- 直接从上传脚本 stdout 抓：
  - `Video ID:`
  - `https://youtu.be/...`
- 汇报时优先给短链接 `https://youtu.be/<id>`

## 推荐视频输入
如果原始视频兼容性可疑，尤其要先转码后再发 Instagram；其余平台可直接复用转码后版本。

当前实测稳定输入示例：
`/root/.hermes/private_tasks/coco/instagram_ready/sakura_ig.mp4`

### Telegram 来的视频如何取
如果主人在 Telegram 里说“就用这个视频 / 我已经发给你了”，不要再次要求绝对路径；应先在本机 Hermes 媒体缓存中定位最近收到的视频文件：
- 优先查：`/root/.hermes/cache/video/`
- 常见文件名形态：`video_*_<原文件名>.MOV` / `.mp4`
- 可先按最近 30 分钟新文件筛选，再选最新一份作为默认输入

示例定位命令：
```bash
find /root/.hermes/cache/video /tmp -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.m4v' -o -iname '*.webm' -o -iname '*.avi' \) -mmin -30 2>/dev/null | head -200
```

补充经验：
- Telegram 上传的 iPhone 视频经常是 `.MOV`
- 统一入口脚本可直接吃 `.MOV`，不必因为扩展名不是 `.mp4` 就先拒绝

## 一次真实发布后的汇报格式
纯文本直接回：
```text
1. 平台名字：抖音
标题：日本的樱花开了
发布时间：2026-04-16 03:52 CST
视频 http 链接：https://www.douyin.com/video/...
```

如果平台失败：
- 不要只说失败
- 要写清失败原因，例如：
  - `Missing X server or $DISPLAY`
  - `token expired`
  - `2207076`
  - `IP risk 300012`

## 本次沉淀的关键经验
1. 当前统一入口产品定义已演进为“一键7发”：默认平台列表包含抖音、TikTok、小红书、Instagram、YouTube、Facebook、X；执行顺序仍是两段式——先跑五个主平台，再在 YouTube 成功拿到链接后分发 Facebook/X。
2. 若主人说“我发给你的视频”，不要猜缓存文件；必须先确认 Telegram 视频真的落地到服务器，再把原视频回发给主人核对内容，得到确认后才发布。
3. 主人确认后，默认优先用原视频发布；不要擅自转码。只有主人明确要求转码，或平台兼容性确实报错时，才再转码为 H.264 + AAC + yuv420p + faststart 的 MP4。
4. 结果汇报默认附可直接打开的链接；若部分平台受阻，先汇报已成功平台，再单独补发失败平台。
5. 抖音/TikTok 的 Playwright 持久化 profile 发布必须带 `DISPLAY=:99`；后台/cron 场景要直接用 `xvfb-run -a python3 ...` 包裹子脚本更稳，否则仍可能报 `Missing X server or $DISPLAY`。
6. TikTok 对 Telegram / iPhone 传上来的 `.MOV` 更容易出现 `Something went wrong / Retry`；若主人允许转码，实测更稳的做法是先转成 `.mp4` 再传。但若主人要求“直接用原视频发”，必须优先按原视频执行。
7. X 二阶段分发里，`one_click_publish.py` 使用的 token 文件路径必须与 `x_oauth_refresh.py` 读取的路径保持一致；当前应优先对齐到 `/home/stevewu/.openclaw/secrets/x_posting.json`，否则会出现 refresh 成功但 post_tweet 401 的假故障。
8. 抖音视频补跑时，如果标题/描述没有真正填入，后台可能会生成“无作品描述/空文案”的重复视频；发现这种情况时，不要把它报成“完全成功”，应明确提示主人这是可见缺陷，并优先回查最新 `aweme_id` / `share_url`。
9. TikTok 发布后若返回 `under_review` 且 `privacy = Only me`，属于“已成功创建内容，但当前非公开”，必须单列说明，不要误报 Everyone/public。
10. 小红书若公开页受风控，允许只报后台回查成功，不要编造公开直链；后台回查时优先打开 `https://creator.xiaohongshu.com/creator/note` 检查“最新笔记”是否出现目标标题。
11. Instagram 真正稳定的关键不是只转码，而是“等待公开视频 URL 真正可访问后再提交 Meta”；若只拿到 container id 而没有 permalink，应报“已提交待回查”，不要误报成功。
12. 如果主人给的是“图文”，不要默认把最近几张图片都当成同一组素材；必须先核对 `~/.hermes/image_cache/` 最近图片是否都是真正文案配图，避免把工作台截图、聊天截图误混进图组。
13. 抖音图文/图片作品不一定生成 `video/<aweme_id>` 直链；很多时候会返回 note 分享链接：
   - `https://www.iesdouyin.com/share/note/<aweme_id>/...`
14. 抖音图文作品时，`item_title` 可能为空；匹配与回查时要优先看 `desc`。
15. Instagram 图片/视频如果通过临时 trycloudflare URI 暴露，除了 Meta 侧 `Media download has failed` / `The media URI doesn't meet our requirements` 外，本机也可能直接测到 `530`；这说明公网媒体链接本身不稳。此时不要误报成功，应先换更稳的公网地址或先验证 URL 真能从外部访问。
16. Instagram 若发布脚本返回 `HTTP 401 Unauthorized`，优先判定为 token/授权问题，不要继续把根因归到编码或封装。
17. 如果主人临时发来新的 Instagram token，不要直接开传；先对 `GET /me` 与 `GET /{ig-business-account-id}` 做只读校验。若返回 `OAuthException code=190, error_subcode=463`，说明 token 已过期，应立即停止发布并提示用户更换 token。
## 验证
发布后至少做这些核验：
- 抖音：`work_list` 有新 `aweme_id`
- TikTok：内容列表出现新标题和 `/@user/video/...` 链接
- 小红书：创作后台“最新笔记”出现标题
- Instagram：拿到 `permalink`
- YouTube：拿到 `youtu.be/<id>`
