# Post-publish link retrieval notes

Context captured from a Weixin Channels publishing session where the video was successfully published via noVNC/manual browser control, but the share link was still pending.

## Failure pattern
- Publishing succeeded visually in the browser (`已发表` / success state), but the browser/noVNC processes were closed immediately afterward for security.
- The cookie file under `auto-weixin-video/cookies/weixin_video.json` was old and not refreshed by the manual login session.
- A later headless attempt to open `https://channels.weixin.qq.com/platform/post/list` redirected to `https://channels.weixin.qq.com/login.html`.
- The login watcher script failed to save state because `locator("body").inner_text()` hit a strict-mode error when multiple `body` nodes/frames existed.

## Reusable lesson
Treat “publish video” and “deliver video link” as two separate completion gates:
1. Publish gate: page shows publish success / `已发表`.
2. Delivery gate: a shareable work URL has been copied from Content Management / post list and sent to the user.

Do not close the remote browser stack between these gates unless the user explicitly accepts re-login risk.

## Recommended link retrieval flow
1. Keep the same visible browser/profile after publishing.
2. Navigate to:
   `https://channels.weixin.qq.com/platform/post/list`
   - 实测该 URL 可能最终落到 `https://channels.weixin.qq.com/platform` 首页，但首页下方仍会展示“最近视频”，可以直接从这里复制最新视频链接。
3. Locate the latest work by short title, timestamp, or thumbnail.
   - 本次实战中，最新作品出现在“最近视频”第一条，发布时间为 `2026年05月05日 23:34`。
   - 页面文本能看到“分享 / 弹幕管理 / 评论管理 / 修改描述和封面 / 可见权限 / 删除”。
4. Open the item’s details or click the visible `分享` action, then look for `视频链接 / 复制视频链接`.
   - 注意：DOM 里可能存在多个隐藏的 `分享`、`复制视频链接` 节点；Playwright `get_by_text(...).first()` 容易点到隐藏节点或列表外模板，导致“复制视频链接 is not visible”。
   - 更稳的做法是先截图/视觉定位，再用坐标点击**最新视频第一行右侧可见的“分享”按钮**。
   - 在 1365×900 视口、首页“最近视频”列表中，本次第一条分享按钮中心约为 `(849, 588)`；只能作为参考，实际要以截图/vision 重新确认。
5. Copy and deliver the link.
   - 点击 `分享` 后必须确认弹窗真的出现；如果截图里没有浮层/遮罩/`复制视频链接`，说明分享菜单没有打开，不要继续点隐藏 DOM。
   - 弹窗出现后优先点击可见的 `复制视频链接`，再读剪贴板或用 noVNC 人工复制。
6. Only then kill cloudflared/websockify/x11vnc/Xvfb.

## If the session was already closed
1. Check whether the post list redirects to login.
2. If redirected, reopen noVNC and ask the user to scan again.
3. After login, explicitly persist state with Playwright if possible:
   ```python
   await context.storage_state(path="/root/.agents/skills/auto-weixin-video/cookies/weixin_video.json")
   ```
   实测登录后日志应能看到类似：
   ```text
   STATUS https://channels.weixin.qq.com/platform/post/list ... 伦敦的鹰
   COOKIE_SAVED /root/.agents/skills/auto-weixin-video/cookies/weixin_video.json
   ```
4. Avoid `locator("body")` strict mode checks; prefer:
   ```python
   text = await page.locator("body").first.inner_text()
   # or
   html = await page.content()
   ```
   plus URL checks and stable page elements.
5. 如果 headless 读取页面成功但点击分享无效：
   - 不要相信隐藏 DOM 里的 `复制视频链接` 数量；先截图确认弹窗是否打开。
   - Playwright 点击失败时，切到可视桌面用 `xdotool` 坐标点击，或让主人人工点开分享菜单。
   - 每次点击分享后都保存截图，例如 `/tmp/weixin_after_share.png`，用 vision 判断是否出现弹窗；没有弹窗就重新定位可见按钮。
6. 获取链接完成后，立刻关闭公网远程入口，避免 cloudflared/noVNC 长时间暴露。

## User-facing wording
If link retrieval needs a second login, say it directly and briefly:

“主人，视频已发表，但取链接要进作品列表；刚才发布用的临时登录态没持久保存，需要再扫码一次。我拿到链接后再关闭远程窗口。”
