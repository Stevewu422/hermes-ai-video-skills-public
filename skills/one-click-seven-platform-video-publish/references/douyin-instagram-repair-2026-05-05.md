# 2026-05-05 抖音 / Instagram 一键发布修复记录

## 场景
一键 7 发后，用户指出第 6/7 平台（抖音、Instagram）没有发布成功或没有拿到成功链接，需要只修复这两个平台，避免重复发其他平台。

## 抖音修复结论
- 原 `publish_douyin.py` 已经点到发布，返回 `clicked_publish=true`，但状态是 `submitted`，原因是脚本按 title/desc 匹配 `work_list`；抖音实际把描述保存为空，导致匹配不到。
- 正确处理：不要立刻重发；先查 `work_list` 最新作品。
- 本次通过 `work_list` 确认最新作品：
  - `aweme_id=7636312057679301931`
  - `item_id=7636312057679302000`
  - duration ≈ 148s，与本地视频 148s 匹配
  - 直链：`https://www.douyin.com/video/7636312057679301931`
- 已给脚本加兜底：如果 clicked 但 caption 未匹配，使用 `latest_work_list_duration_fallback`，要求最新作品时长与本地视频时长接近。

## Instagram 修复结论
原失败模式：
- container 状态 `ERROR`
- Graph API 报 `2207076/2207077 Media download has failed` 或 `Video download failed`

实测有效修复：
1. 不再走旧脚本 `instagram-publish-local`。
2. 先把原视频转成兼容 MP4：
   - H.264
   - AAC
   - yuv420p
   - fps=30
   - `-movflags +faststart`
   - scale 到 1080 宽，保持偶数高
3. 上传到 Litterbox/Catbox 拿公网 URL。
4. Graph API：
   - `POST /{ig-business-account-id}/media`
   - payload: `video_url`, `caption`, `media_type=REELS`, `share_to_feed=true`
   - 轮询 `GET /{creation-id}?fields=id,status_code,status`
   - `POST /{ig-business-account-id}/media_publish`
   - `GET /{media-id}?fields=id,media_type,media_product_type,permalink,shortcode,timestamp`

本次成功结果：
- `permalink=https://www.instagram.com/reel/DX8yXkEADQU/`
- `media_id=18083466338429347`
- `shortcode=DX8yXkEADQU`

## 已落地脚本
- `/root/.hermes/private_tasks/coco/multi_publish/publish_instagram_graph_reel.py`
- `/root/.hermes/private_tasks/coco/multi_publish/publish_douyin.py`
- `/root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py`

## 验证命令
```bash
DIR=/root/.hermes/private_tasks/coco/multi_publish
python3 -m py_compile "$DIR/one_click_publish.py" "$DIR/publish_douyin.py" "$DIR/publish_instagram_graph_reel.py"
python3 "$DIR/one_click_publish.py" \
  --video /path/to/video.mp4 \
  --title dryrun \
  --description dryrun \
  --platforms douyin,instagram \
  --dry-run
```

## Pitfalls
- `submitted` 不等于失败；先查 `work_list`，避免重复发抖音。
- Instagram container download failed 不一定是 token 问题；若 token 只读/发布校验正常，优先处理公网 URL 和视频编码兼容性。
- 修发布脚本前先备份；修完只跑 dry-run，除非用户明确要求重发。
