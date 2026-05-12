# 图片转视频后一键 7 发实战记录（2026-05-04）

## 场景
主人发来单张横版宣传图，要求“一键发7媒体”，标题为“继续教大家写skill”。当前统一入口只接受 `--video`，因此先将图片转为短 MP4，再走一键 7 发。

## 已验证步骤
```bash
IMG=/root/.hermes/image_cache/img_3c506b494d90.jpg
OUTDIR=/root/.hermes/private_tasks/coco/multi_publish/prepared/skill_meeting_YYYYmmdd_HHMMSS
mkdir -p "$OUTDIR"
cp -a "$IMG" "$OUTDIR/source.jpg"
ffmpeg -y -loop 1 -i "$IMG" -t 15 -r 30 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,format=yuv420p" \
  -c:v libx264 -preset veryfast -crf 18 -movflags +faststart \
  "$OUTDIR/skill_meeting_image_video.mp4"
```

Dry run:
```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video "$OUTDIR/skill_meeting_image_video.mp4" \
  --title '继续教大家写skill' \
  --description "$DESC" \
  --privacy public \
  --dry-run
```
Dry run returned `mode_name=one_click_seven_publish` and platforms: douyin, tiktok, xiaohongshu, instagram, youtube, facebook, x.

## Approval checkpoint
Because input was an image and output became a video, send the generated MP4 back to主人 first:
```text
MEDIA:/absolute/path/to/skill_meeting_image_video.mp4
```
Only after主人 says “确认发布” should the formal publish command run.

## Observed result
Formal publish produced:
- douyin: `submitted` (no public link returned)
- tiktok: `success`, link `https://www.tiktok.com/@stevewu0422/video/7635956194057784584`
- xiaohongshu: `success`, raw `video_publish_attempted https://creator.xiaohongshu.com/publish/publish` (no public note link returned)
- instagram: `failed`, raw stopped at `Public video URL: ...` then `Publishing to Instagram...`
- youtube: `failed`, raw showed token refresh failed, browser auth opened, then `Error: Authentication timeout`
- facebook: `skipped`, reason `youtube_not_success_or_link_missing`
- x: `skipped`, reason `youtube_not_success_or_link_missing`

## Pitfalls
- Do not report “7 platforms succeeded” when YouTube fails; Facebook/X depend on YouTube public link in this workflow.
- If YouTube auth times out, fix OAuth separately before retrying second-stage Facebook/X.
- If Instagram fails with only partial stdout, inspect token/stderr before blaming media conversion.
