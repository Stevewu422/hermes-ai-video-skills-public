# Example Commands

## 1) Dry run

```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --dry-run
```

## 2) Full 7-platform publish

```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public
```

## 3) Publish only first-stage platforms

```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --platforms douyin,tiktok,xiaohongshu,instagram,youtube
```

## 4) Disable Facebook/X second-stage crosspost

```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --no-crosspost-facebook-x
```

## 5) Partial platform run

```bash
python3 /root/.hermes/private_tasks/coco/multi_publish/one_click_publish.py \
  --video /path/to/video.mp4 \
  --title '标题' \
  --description '描述' \
  --privacy public \
  --platforms youtube,facebook,x
```

Note: Facebook/X will only actually run after YouTube returns a public link.
