# 微信视频号方案 B 智能发布器会话沉淀

## 场景
主人问“微信视频发帖子，有更智能的方式吗？”并要求尝试方案 B。

## 调研结论
- 微信官方文档页 `https://developers.weixin.qq.com/doc/channels/api/channels/` 标题为“视频号助手API 接口列表”。
- 页面可见接口类别包括：直播记录、直播预约、获取视频号账号信息、橱窗商品、留资、电商概览/带货数据等。
- 本次未确认官方有稳定公开的“上传并发布视频号作品”API。
- 因此不建议使用第三方“代发布 API”，优先用浏览器自动化。

## 本次落地
脚本路径：
`/root/.hermes/scripts/weixin_video_smart_publisher.py`

能力：
- Playwright 启动 Chromium
- 支持 storage_state cookie 或 persistent profile
- check-login 模式识别 `need_login` / `create_page` / `platform_logged_in`
- headed 模式配合 Xvfb/noVNC 等待主人扫码并保存新 storage_state
- publish 模式支持上传 mp4、填写描述/短标题、轮询上传完成、截图、JSON report
- 默认不点击发布；必须显式 `--click-publish`

## 验证结果
- Playwright 可用：`python3 -m playwright --version` 返回 `Version 1.58.0`
- Chromium executable：`/root/.cache/ms-playwright/chromium-1208/chrome-linux64/chrome`
- 旧 cookie 文件存在但已失效：`/root/.agents/skills/auto-weixin-video/cookies/weixin_video.json`
- headless 检测进入 `https://channels.weixin.qq.com/login.html`，状态识别为 `need_login`
- 已通过 Xvfb + x11vnc + websockify + cloudflared 开出 noVNC，并用视觉确认页面显示微信视频号助手登录二维码。

## 推荐后续流程
1. 先跑 check-login。
2. 若需要扫码，开 Xvfb/noVNC/cloudflared。
3. 启动 `--wait-login-timeout 1800 --keep-open` 登录等待器。
4. 主人扫码后保存 storage_state。
5. 发布时先不加 `--click-publish`，等截图确认上传和文字无误。
6. 真正发布后，进入作品列表取链接再关闭公网入口。

## 安全注意
- cloudflared trycloudflare 链接只是临时公网入口，用完应关闭。
- 不要把主账号交给第三方代发 API。
- 微信视频号发布是外发动作，点击发布前必须让主人确认或使用明确授权。
