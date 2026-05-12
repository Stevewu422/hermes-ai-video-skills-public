# 一键 7 发健康审计记录（2026-05-04）

## 触发场景
主人问“一键发 7 媒体还差哪个没有通”。需要基于最近发布结果、补发记录、token 读验证和统一入口 dry-run，区分：
- 已通
- 半通/可提交但不是完全公开
- 未通/失败

## 本次核验入口
- 主入口：`/root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py`
- dry-run 验证命令示例：
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /root/.hermes/private_tasks/coco/multi_publish/prepared/skill_meeting_20260504_164829/skill_meeting_image_video.mp4 \
  --title test \
  --description test \
  --privacy public \
  --dry-run
```
- 期望 dry-run 中应看到：
  - `mode_name=one_click_seven_publish`
  - `primary_platforms=[douyin,tiktok,xiaohongshu,instagram,youtube]`
  - `crosspost_platforms=[facebook,x]`
  - `second_stage_crosspost=true`

## 本次结论
真正还没完全打通的是：Instagram 视频/Reels 链路。

平台状态：
- YouTube：已通；补发成功 `https://youtu.be/eW7gGu9RGr4`
- Facebook：已通；Page token 修复后文字+YouTube 链接补发成功 `https://www.facebook.com/1297959189096863/posts/1305153535044095`
- X：已通；补发成功 `https://x.com/i/web/status/2051228823640052004`
- Instagram：半通；图片帖已通 `https://www.instagram.com/p/DX6bQf9FBZw/`，但视频/Reels 容器处理失败，不应把图片兜底误报为视频链路完全通
- TikTok：可发但不是完全公开；结果可为 success，同时 `review_state=under_review` 且 `privacy=Only me`，汇报时必须标注
- 抖音：可提交；脚本可看到 submitted / 发布成功前端信号，但无公开直链，算“提交链路通，直链回查未完善”
- 小红书：可提交；`video_publish_attempted` 可算动作通，但无公开直链，算“发布动作通，直链回查未完善”

## 本次用到的关键文件
- 最近主发布结果：`/root/.hermes/private_tasks/coco/multi_publish/prepared/skill_meeting_20260504_164829/publish_result_20260504_164926.json`
- YouTube/Facebook/X 补发结果：`/root/.hermes/private_tasks/coco/multi_publish/prepared/skill_meeting_20260504_164829/publish_youtube_fbx_wuyunsong_20260504_171345.json`
- Facebook token 修复后补发：`/root/.hermes/private_tasks/coco/multi_publish/prepared/skill_meeting_20260504_164829/facebook_repost_page_token_20260504_180715.json`
- Instagram 图片兜底发布：`/root/.hermes/private_tasks/coco/multi_publish/prepared/skill_meeting_20260504_164829/instagram_image_publish_final.json`

## Token/脚本核验经验
- Facebook 统一脚本默认读：`/root/.hermes/private_tasks/coco/facebook_graph_api.env`，不是 `/root/.openclaw/secrets/facebook_page.env`。
- Facebook 读验证可请求 `/{FACEBOOK_PAGE_ID}?fields=id,name`；本次返回 `id=106821447622345, name=N95 mask`，说明 Page token 当前可读。
- Instagram token 文件：`/root/.openclaw/secrets/instagram_token.env`；读验证请求 `/{INSTAGRAM_BUSINESS_ACCOUNT_ID}?fields=id,username`，本次返回 `username=stevewu83`。
- X refresh 脚本使用 `/home/stevewu/.openclaw/secrets/x.env` 和 `/home/stevewu/.openclaw/secrets/x_posting.json`；主入口中的 `X_TOKENS` 应指向 `/home/stevewu/.openclaw/secrets/x_posting.json`。
- YouTube 当前 token 在 `/root/.agents/skills/youtube-publisher/scripts/.youtube-token.json`；频道必须是 wuyunsong 对应频道，避免误用 ingoldafrica。

## 汇报口径
不要笼统回答“7 发通/没通”。推荐分三类：
1. 已通：YouTube、Facebook、X
2. 半通：Instagram（图片通，视频/Reels 未完全通）、TikTok（under_review/Only me）
3. 可提交但需完善直链回查：抖音、小红书

优先修复顺序：
1. Instagram 视频/Reels 链路
2. TikTok 公开发布状态，避免 Only me
3. 抖音/小红书发布后直链回查
