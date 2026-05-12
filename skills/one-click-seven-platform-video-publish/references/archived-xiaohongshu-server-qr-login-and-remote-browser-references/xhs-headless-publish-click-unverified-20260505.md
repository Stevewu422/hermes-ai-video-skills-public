# 小红书 headless 点击发布但未入笔记管理案例（2026-05-05）

## 场景

用户要求补发最后一条视频到小红书，并要求“发完给链接确认”。视频、标题、正文均已通过 Playwright/cookie 链路填入创作后台，脚本也定位到红色“发布”按钮并执行点击。

## 关键现象

- 发布脚本日志出现：`CLICK_BY_LOCATOR` / `AFTER_CLICK_8S_URL https://creator.xiaohongshu.com/publish/publish`
- 页面正文仍包含：`暂存离开 | 发布 | 笔记预览`
- 点击后截图显示仍停留在编辑页，底部红色“发布”按钮仍可见
- 未见明显红字错误、验证码、内容违规提示或成功提示
- 连续回查 `https://creator.xiaohongshu.com/new/note-manager` 9～12 次，最新笔记仍是旧标题
- JSON 结果：`verified=false`，`link=null`

## 结论

不能把“按钮已点击”或 `video_publish_attempted` 当作发布成功。小红书可能存在 headless 点击未真正提交、前端隐藏拦截、真人校验或页面事件未触发等情况。

真正成功标准：

1. 发布后跳出编辑页，或出现明确“发布成功 / 审核中 / 已提交”等反馈；并且
2. 笔记管理页最新列表出现目标标题；或
3. 能拿到公开笔记链接。

只满足脚本点击动作，不算成功。

## 推荐处理

当出现该模式时：

1. 停止重复 headless 自动发布。
2. 启动 noVNC：`Xvfb :99` + `x11vnc` + `websockify` + `cloudflared`。
3. 直接打开：`https://creator.xiaohongshu.com/publish/publish?source=official`。
4. 给用户可操作的 `...trycloudflare.com/vnc_auto.html` 前先验证：
   - `curl -I http://127.0.0.1:6080/vnc_auto.html`
   - `DISPLAY=:99 xwininfo -root -tree` 能看到 Camoufox 窗口
   - 抓屏能看到小红书创作后台“上传视频”页面
5. 人工逐步上传/点击发布，观察页面真实反馈。
6. 发布后回查笔记管理列表，不要伪造公开链接。

## 本次有效远程窗口验证点

- noVNC 本地入口 HTTP 200
- Cloudflare tunnel 返回 `...trycloudflare.com/vnc_auto.html`
- `xwininfo` 显示：`小红书创作服务平台 — Camoufox`
- 截图确认页面在：发布笔记 → 上传视频
