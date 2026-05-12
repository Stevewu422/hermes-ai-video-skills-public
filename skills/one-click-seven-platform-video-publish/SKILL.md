---
name: one-click-seven-platform-video-publish
description: 在当前服务器上一键把同一条视频发布到 7 个平台：抖音、TikTok、小红书、Instagram、YouTube、Facebook、X；并按平台返回状态、发布时间与直链/结果。
tags: [social-media, video-publishing, douyin, tiktok, xiaohongshu, instagram, youtube, facebook, x, bilibili]
version: 1.1
author: Hermes Agent
---

# 一键 7 发视频发布

## Umbrella consolidation notes

This is the class-level umbrella for social/video publishing operations on this server. It absorbs older one-platform or narrower platform bootstrap skills as labeled subsections: five-platform legacy publishing, Douyin/TikTok Studio browser upload, Xiaohongshu cookie/QR login and publishing, Bilibili visual upload, Weixin video recovery, and YouTube→Facebook/X crosspost. Platform-specific login/recovery details belong in `references/`; reusable wrappers belong in `scripts/`.

## 何时使用
当主人要把同一个视频一次性发到以下 7 个平台时：
- 抖音
- TikTok
- 小红书
- Instagram
- YouTube
- Facebook
- X

也适用于主人在 7 发之后要求追加 Bilibili/B站发布；Bilibili 当前按“扩展平台/可视化登录上传”处理，不要假装已纳入一键脚本主链路。

适用触发词：
- “一键 7 发”
- “全平台发布”
- “把这个视频都发出去”
- “7个平台一起发”

## 核心结论
当前统一入口已经是“一键 7 发”，不是旧的“五平台直发”定义。

执行顺序是两段式：
1. 第一段先跑 5 个主平台：douyin / tiktok / xiaohongshu / instagram / youtube
2. 第二段只有在 YouTube 成功拿到公开链接后，才继续分发到：facebook / x

Facebook 和 X 默认不是重复上传原视频，而是发布：
- 文案
- YouTube 公开链接

## 当前本机统一入口
主入口脚本：
`/root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py`

基础用法：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public
```

仅预检参数：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --dry-run
```

只发部分平台：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --platforms douyin,tiktok,youtube
```

禁用第二阶段 Facebook / X：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --no-crosspost-facebook-x
```

## 平台与实现
### 第一段：5 个主平台
1. 抖音：`publish_douyin.py`（发布后必须用 `work_list` 回查；若文案被抖音保存为空，兜底按最新作品 + 视频时长接近确认 aweme_id）
2. TikTok：`publish_tiktok.py`
3. 小红书：复用 `xhs-publish-video`
4. Instagram：`publish_instagram_graph_reel.py`（本机专用 Graph API Reels wrapper；自动转兼容 MP4、上传临时公网 URL、轮询 container、publish 后返回 permalink）
5. YouTube：复用 `youtube-upload.ts`

### 第二段：2 个分发平台
6. Facebook：YouTube 成功后，调用 `facebook_page_publish.py` 发送“文字 + YouTube 链接”
7. X：YouTube 成功后，先 refresh token，再调用 `post_tweet.py` 发送“文字 + YouTube 链接”

## 关键路径与依赖
- 主目录：`/root/.hermes/private_tasks/coco/multi_publish/`
- 抖音脚本：`/root/.hermes/private_tasks/coco/multi_publish/publish_douyin.py`
- TikTok 脚本：`/root/.hermes/private_tasks/coco/multi_publish/publish_tiktok.py`
- 小红书脚本：`/root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video`
- Instagram 脚本：`/root/.hermes/private_tasks/coco/multi_publish/publish_instagram_graph_reel.py`
  - 旧脚本 `/root/.openclaw/workspace/skills/instagram-video-publisher/scripts/instagram-publish-local` 可作参考，但不要默认复用；实测旧链路容易在 Graph video fetch / 本机硬编码路径上失败。
- YouTube 脚本：`/root/.agents/skills/youtube-publisher/scripts/youtube-upload.ts`
- Facebook 单入口：`/root/.hermes/private_tasks/coco/facebook_page_publish.py`
- X 发帖脚本：`/root/.openclaw/workspace/openclaw-shared-skills/scripts/x_publisher/post_tweet.py`
- X refresh 脚本：`/root/.openclaw/workspace/openclaw-shared-skills/scripts/x_publisher/x_oauth_refresh.py`

### 扩展平台：Bilibili/B站（当前可视化登录上传）
Bilibili 当前不在 `one_click_publish.py` 的 7 平台主链路里；若主人要求“再发 B站/Bilibili”，先按单平台追加发布处理：
1. 从最近的 `publish_result.json` 或会话记录定位原视频、标题、文案；优先复用已落地文件，必要时用 Telegram personal/tdl 回拉附件。
2. 用 `ffprobe` 核验视频存在、大小、时长、分辨率和音频。
3. 检查本机是否已有 B站登录凭据；若搜索不到 `bilibili` / `SESSDATA` / `bili_jct` / `DedeUserID`，不要猜，启动可视化浏览器让主人扫码登录。
4. 可视化链路：Xvfb `:99` + x11vnc + websockify/noVNC，打开 `https://member.bilibili.com/platform/upload/video/frame`；未登录会跳 `https://passport.bilibili.com/login` 并显示二维码。
5. 主人扫码后再继续上传、填写标题/简介并点击发布；若 B站提示 `请先上传封面`，用 ffmpeg 从视频截 4:3 与 16:9 两张封面上传后再提交；发布后必须到创作中心稿件管理回查标题并提取 `BV...` 链接。

Bilibili 可视化登录上传 bootstrap 细节见 `references/bilibili-visual-upload-bootstrap-2026-05-08.md`。

## 输出结构
统一返回 JSON，关键字段包括：
- `mode_name` = `one_click_seven_publish`
- `primary_platforms`
- `crosspost_platforms`
- `selected_platforms`
- `results[]`
  - `platform`
  - `status`
  - `link`
  - `reason`
  - `raw`
  - 以及平台特有字段如 `video_id` / `post_id` / `tweet_id`

## 关键经验
1. 主人说“我发给你的视频”时，不要猜缓存；先确认 Telegram 视频确实落地到服务器，再把原视频回发给主人核对，确认后才发布。若 gateway 日志显示 `Failed to cache video: File is too big`，不要直接让主人反复重发；优先用已登录的 Telegram personal/tdl 从聊天历史按消息 ID 回拉视频，`ffprobe` 核验后再回发核对。
2. 默认优先用原视频，不要擅自转码；只有平台兼容性报错或主人明确要求时才转码。
3. 抖音和 TikTok 的持久化 profile 发布必须跑在 `xvfb-run -a` + `DISPLAY=:99` 环境下，否则容易报 `Missing X server or $DISPLAY`。
4. TikTok 对 `.MOV` 更容易出错；当前统一入口会先尝试转成 `.tiktok_ready.mp4` 后再传。
5. Instagram 若输入为 `.MOV`，统一入口会尝试生成 `.instagram_ready.mp4`；但真正稳定关键仍是媒体 URL 可访问和 token 有效。
6. Facebook / X 不是原视频二传，而是 YouTube 成功后的“文字 + YouTube 链接”二阶段分发。
7. 如果 YouTube 没成功拿到公开链接，Facebook / X 应返回 `skipped`，原因是 `youtube_not_success_or_link_missing`。
8. YouTube 授权账号必须先验频道：当前主人要求使用 `wuyunsong@gmail.com` 对应 YouTube 账号；不要误用 ingoldafrica（GPT/Codex OAuth 邮箱，实测无 YouTube 频道且上传 Unauthorized）。补发 YouTube 前先确认 `channels.list(mine=true)` 返回频道，已验证频道 ID：`UC98mbhUN1C3_-N4K3-Rh_Sg`。
9. 汇报给主人时，默认附可直接打开的链接；若平台只拿到“已提交待审核/待回查”，要明确标注，不要误报完全成功。YouTube 对外汇报优先使用标准 watch 链接 `https://www.youtube.com/watch?v=<video_id>`，不要只回 `https://youtu.be/<video_id>`，避免主人认为链接格式错误。
9. Instagram 若返回 `failed` 且 raw 只有 `Public video URL` / `Publishing to Instagram...`，不要只看 stdout；要立刻检查 stderr。实测 `HTTP Error 401: Unauthorized` 基本是 `/root/.openclaw/secrets/instagram_token.env` token 失效/不匹配，不要继续怀疑视频文件、cloudflared 或 caption。
10. Facebook 二阶段分发若报 `OAuthException code=190 error_subcode=463`，就是 Page access token 已过期；需要重新拿 User token 后通过 `/me/accounts` 提取 Page token，不能直接把 User token 写进 PAGE_ACCESS_TOKEN。
11. 若主人要发的是“单张图片 + 长文案”，而当前统一入口只支持 `--video`，不要假装能直接 7 发图片。先明确说明当前本机统一入口是视频链路，然后可选用“图片转短视频”兜底：
   - 输入图片建议优先选主题图，不要把无关配图混进去
   - 用 `ffmpeg -loop 1` 把图片生成为 9:16 的短 mp4（当前实战可用参数：`scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,format=yuv420p`，时长可先用 12～15 秒）
   - 再把该 mp4 走现有 `one_click_publish.py --video ...` 统一入口
   - 发布前把生成的 MP4 原样回发给主人核对；主人明确“确认发布”后再正式执行
   - 对外汇报时必须明确：这次走的是“图片转视频后的一键 7 发”，不是原生图文 7 发
12. 实战失败模式：YouTube token refresh 失败并触发浏览器重授权时，可能卡到 `Authentication timeout`；这会导致 Facebook/X 二阶段分发 `skipped: youtube_not_success_or_link_missing`。汇报时要分清：TikTok/小红书/抖音是否已提交成功，YouTube/Facebook/X 是否失败/跳过，不要笼统说“7 发成功”。Instagram 若 raw 只停在 `Publishing to Instagram...` 且无 stderr，也按 failed 回报并提示下一步查 token/stderr。
13. 若同一批素材里混有主题图和无关配图，默认只选与文案主题一致的主图生成视频素材；不要擅自把无关夜景/辅助图混入成片。
14. 主人问“一键 7 发还差哪个没通”时，必须区分“已通 / 半通 / 可提交但缺直链回查 / 未通”：
   - Instagram 图片帖成功不等于视频/Reels 链路完全打通；若视频容器处理失败，只能报“图片通、视频未完全通”。
   - TikTok `success` 但 `under_review` 或 `Only me` 时，不能报完全公开成功。
   - 抖音/小红书只有 submitted 或 `video_publish_attempted`、无公开链接时，算发布动作通但直链回查未完善。
   - Facebook env 默认是 `/root/.hermes/private_tasks/coco/facebook_graph_api.env`；不要误查 `/root/.openclaw/secrets/facebook_page.env` 后判断缺 token。
   - X token 路径应按脚本实际配置核验，当前统一入口使用 `/home/stevewu/.openclaw/secrets/x_posting.json`。

更多本次图片转视频发布实战细节见 `references/image-to-video-seven-publish-2026-05-04.md`。

一键 7 发健康审计与“已通/半通/未通”判定口径见 `references/seven-platform-health-audit-2026-05-04.md`。

15. 2026-05-05 实战修复：Instagram 视频链路不要再默认走旧 `instagram-publish-local`。当前本机稳定实现是 `publish_instagram_graph_reel.py`：先用 ffmpeg 转 H.264/AAC/yuv420p/faststart 的兼容 MP4，再上传 Litterbox/Catbox 临时公网 URL，Graph API 用 `media_type=REELS` + `share_to_feed=true` 创建 container，轮询到 `FINISHED` 后 `media_publish`，最后回查 `permalink/shortcode/media_id`。若 container 报 `2207076/2207077 Media download failed`，优先怀疑公网 URL 或视频编码兼容性，先重编码再换直链，不要继续改 caption。
16. 2026-05-05 实战修复：抖音发布后若 `clicked_publish=true` 但结果仍是 `submitted`，不要急着重发，避免重复作品。先查该实例 `work_list`，因为抖音可能把作品描述保存为空，导致按 caption 匹配不到。可用最新作品 + 本地视频时长接近（例如差值 ≤3 秒）兜底确认 `aweme_id/item_id` 并拼 `https://www.douyin.com/video/<aweme_id>`。只有确认没有新增且前端也无受理信号时，才考虑重新发布。
17. 脚本改动后必须先备份，再做 `python3 -m py_compile` 和 `--dry-run`；dry-run 只验证参数和平台选择，不会发布，适合修复一键发布入口后防误发。

更多 2026-05-05 抖音/Instagram 修复细节见 `references/douyin-instagram-repair-2026-05-05.md`。

18. Bilibili/B站追加发布当前不是一键 7 发脚本的一部分。实战应先从上一轮结果文件定位原视频/标题/文案（例如 `/root/.hermes/private_tasks/coco/multi_publish/20260505_queshen/publish_result.json`），`ffprobe` 核验后启动可视化浏览器。若没有现成 B站 cookie/token，本机会跳转到 `passport.bilibili.com/login` 二维码页；此时必须让主人扫码，不要声称可自动发布。x11vnc 日志里匹配到普通说明文字 `errors` 不代表 noVNC 故障，需以端口/页面可访问性为准。

Bilibili 可视化上传补充记录见 `references/bilibili-visual-upload-bootstrap-2026-05-08.md`。

## 推荐汇报格式
```text
1. 平台：YouTube
状态：success
标题：xxx
链接：https://youtu.be/xxxx

2. 平台：Facebook
状态：success
说明：已按“文字 + YouTube 链接”分发
```

## 验证
至少做这些核验：
- dry-run 输出里 `mode_name` 应为 `one_click_seven_publish`
- `primary_platforms` 应包含 5 个主平台
- `crosspost_platforms` 应包含 `facebook` 和 `x`
- 正式跑完后，`results[]` 应覆盖所选平台
- 若选择 Facebook/X 且 YouTube 成功，应看到第二阶段结果
- 若 YouTube 失败，应看到 Facebook/X 被正确 `skipped`

## 常见坑点
- 不要把旧 skill 名 `five-platform-video-publish` 当成当前产品定义；当前已演进为一键 7 发。
- 不要把 Facebook / X 当成上传视频平台；这里的默认实现是二阶段链接分发。
- 不要在结果里把 TikTok `under_review` + `Only me` 误报成 public。
- 不要在小红书直链提取失败时编造公开链接。
- 小红书只返回 `video_publish_attempted` 且 `link=null` 时，不要标成完全 `success`；应按“发布动作已提交/待回查”处理，结果状态建议用 `submitted` 或 `needs_verification`，并补跑 creator 后台最新笔记回查。
- 不要在 Instagram 只有提交态、没有 permalink 时误报 success。
