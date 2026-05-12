# XHS publish verification: capture API responses and beware stale repo copies

Session learning: a simple `video_publish_attempted` line is not enough. In one test, an older repo copy under `/root/.openclaw/workspace/xiaohongshu-publisher/scripts/xhs-publish-video` printed `video_publish_attempted` after clicking the button, but backend verification later showed the note was not created.

## What happened

- Title/content: `祝你发财` / `祝你发财。`
- Upload and form fill succeeded.
- Creator backend note-manager did not show the title after publish.
- A Playwright probe that listened to responses captured the real submit endpoint:
  - `https://edith.xiaohongshu.com/web_api/sns/v2/note`
- The API returned:

```json
{"result":-9136,"success":false,"msg":"因违反社区规范禁止发笔记","can_show_err_msg_to_user":true,"need_retry":false}
```

## Practical rules

1. Prefer the maintained shared-skill script when available:
   - `/root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video`
2. Treat standalone repo copies as possibly stale:
   - `/root/.openclaw/workspace/xiaohongshu-publisher/scripts/xhs-publish-video` may only print `video_publish_attempted` and close without API capture or manager verification.
3. For a publish test, always capture response bodies for:
   - `edith.xiaohongshu.com/web_api/sns/v2/note`
   - related `edith.xiaohongshu.com` publish/upload endpoints
4. Only report success when at least one of these is true:
   - submit API returns `success=true/result=0` and gives `data.id` or `share_link`; or
   - creator note-manager shows the target title in latest notes.
5. If API returns `-9136` with `need_retry=false`, stop retrying and report platform/account/content policy block.

## Minimal probe pattern

```python
def on_response(resp):
    u = resp.url
    if 'edith.xiaohongshu.com/web_api/sns/v2/note' in u:
        print(resp.status, u)
        print(resp.text()[:1000])

page.on('response', on_response)
# ... upload, fill, click publish ...
```

## Reporting wording

Use:
- “上传/填表/点击发布链路已触发，但平台接口拒绝创建笔记：`因违反社区规范禁止发笔记`。”

Do not use:
- “已发布成功” based only on `video_publish_attempted`.
