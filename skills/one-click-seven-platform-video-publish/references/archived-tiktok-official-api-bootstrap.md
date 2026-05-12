<!-- Archived from skill: tiktok-official-api-bootstrap; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: tiktok-official-api-bootstrap
description: 用 TikTok 官方 Login Kit + Content Posting API 搭最小可用的视频上传链路；适用于从零开始接 OAuth、拿 token、查询 creator info、初始化上传并轮询状态。
tags: [tiktok, oauth, api, content-posting, video-upload]
version: 1.0
---

# TikTok 官方 API 最小接入

## 何时使用
当主人要求“走官方 TikTok API”而不是网页自动化、Rube/Composio 或第三方集成时使用。

典型场景：
- 需要官方、可复用、可维护的上传链路
- 本机没有现成 TikTok access token / open_id
- 需要先搭 OAuth 登录授权，再走 Content Posting API

## 先说结论
TikTok 官方发视频不是“拿视频就发”。

这次确认后的推荐顺序是：
1. 个人账号优先走 Upload 模式（更稳）
2. 需要全自动直发时，再考虑 Direct Post

两条路径的最小前置：
1. TikTok Developer App
2. App 已添加 Login Kit + Content Posting API 产品
3. 用户完成 OAuth 授权
4. 服务端持有 `access_token`
5. 再根据模式补对应 scope：
   - Upload 模式：`video.upload`
   - Direct Post：`video.publish`

如果这些没齐，只能先搭脚手架，不能真正发帖。

## 已验证的官方要点
本流程中已核实：
- Web 授权页：`https://www.tiktok.com/v2/auth/authorize/`
- Upload 模式初始化接口：`/v2/post/publish/inbox/video/init/`
- Direct Post 初始化接口：`/v2/post/publish/video/init/`
- Creator info 接口：`/v2/post/publish/creator_info/query/`（主要给 Direct Post 用）
- 状态查询接口：`/v2/post/publish/status/fetch/`
- Upload 模式需要的 scope：`video.upload`
- Direct Post 需要的 scope：`video.publish`
- Upload 模式不会直接发帖；用户必须去 TikTok App 的 inbox 通知里继续编辑/确认并完成发布
- Upload 模式有 pending-share 限制：官方文档提到 24 小时内最多可能只有 5 个待确认分享
- 如果 client 未审核（unaudited），Direct Post 可能限制为 private 可见，或拦截非私密发布
- Web redirect URI 必须：
  - 预先注册在 Login Kit
  - 是绝对 `https` 地址
  - 不能带动态 query 参数
  - 不能带 fragment/hash

## 推荐目录
默认落在主人的私有目录：
- `/root/.hermes/private_tasks/coco/tiktok_official_api`

避免把 TikTok app 凭据散落到公共项目目录。

## 最小落地步骤

### 1. 先检查本机是否已有凭据
优先搜索：
- `TIKTOK_CLIENT_KEY`
- `TIKTOK_CLIENT_SECRET`
- `TIKTOK_REDIRECT_URI`
- `access_token`
- `open_id`

如果没有，再进入新建流程。

### 2. 准备 `.env.example`
至少需要：
- `TIKTOK_CLIENT_KEY`
- `TIKTOK_CLIENT_SECRET`
- `TIKTOK_REDIRECT_URI`
- `TIKTOK_AUTH_URL=https://www.tiktok.com/v2/auth/authorize/`
- `TIKTOK_OPEN_API_BASE=https://open.tiktokapis.com`
- `TIKTOK_SCOPES=video.publish`
- `TOKENS_FILE=./data/tokens.json`

注意：
- `TIKTOK_TOKEN_URL` 不要凭记忆硬写；必须从当前官方 Login Kit token 文档核实后再填
- 如果文档页没直接暴露 token 交换端点，宁可留空并提示后续确认，也不要猜

### 3. 起最小 OAuth 回调服务
服务至少实现：
- `/auth/start`：生成 `state`，302 跳 TikTok 授权页
- `/auth/callback`：校验 `state`，读取 `code`，交换 token，保存到 `./data/tokens.json`
- `/healthz`

关键要求：
- token 和 refresh token 只保存在服务端
- 必须校验 CSRF `state`
- 回调返回原始 token 结果，便于第一次调试

### 4. 先选模式，再走对应验证

#### 个人账号默认：Upload 模式
优先接口：
- `/v2/post/publish/inbox/video/init/`

用途：
- 先把视频上传到 TikTok
- 用户后续在 TikTok App inbox 通知里继续完成发布

这个模式更适合：
- 个人号
- 先求稳、先跑通
- 不急着全自动直发

#### 需要全自动直发：Direct Post
再考虑：
- `/v2/post/publish/creator_info/query/`
- `/v2/post/publish/video/init/`

用途：
- 获取 `privacy_level_options`
- 直接发到 TikTok 账号

风险：
- unaudited client 更容易触发 private/限制
- 需要 `video.publish`

### 5. 视频发布的官方顺序

#### 如果走 Upload 模式（推荐给个人号）
1. `POST /v2/post/publish/inbox/video/init/`
2. 从响应取 `publish_id` 和 `upload_url`
3. `PUT upload_url` 上传视频文件流
4. `POST /v2/post/publish/status/fetch/` 轮询状态
5. 明确提醒用户：去 TikTok App inbox 点击通知，继续完成最终发布

#### 如果走 Direct Post
1. `POST /v2/post/publish/creator_info/query/`
2. 读取 `privacy_level_options`
3. `POST /v2/post/publish/video/init/`
4. 从响应取 `publish_id` 和 `upload_url`
5. `PUT upload_url` 上传视频文件流
6. `POST /v2/post/publish/status/fetch/` 轮询状态

### 6. privacy 处理只适用于 Direct Post
`privacy_level` 必须与 creator info 返回的 `privacy_level_options` 匹配。
推荐逻辑：
- 优先用用户指定值
- 如果不在可选列表里，回退到 creator info 第一个可用值

## 推荐最小脚手架文件
- `env_loader.py`：读取 `.env`
- `oauth_server.py`：授权 + 回调 + token 落地
- `tiktok_api.py`：
  - `query_creator_info()`
  - `init_video_publish()`
  - `put_video()`
  - `fetch_post_status()`
- `tiktok_post_video.py`：串联查询、初始化、上传、轮询
- `README.txt`
- `.env.example`

## 视频上传实现细节
`PUT upload_url` 时要带：
- `Content-Type`: 根据视频 MIME，常见 `video/mp4` / `video/quicktime`
- `Content-Length`
- `Content-Range: bytes 0-(N-1)/N`

如果只传单块：
- `chunk_size = video_size`
- `total_chunk_count = 1`

## 实战坑点

### 坑 1：不要把“官方上传 API”误当成“只要 OAuth 就能 public 发帖”
官方文档明确有审核限制：
- unaudited client 可能只能 private
- 甚至在 init 阶段就拦下非私密发布

### 坑 2：不要跳过 creator_info/query
这个接口不只是信息展示；它还是：
- scope 是否通了的早期验证点
- `privacy_level` 可选值的真实来源

### 坑 3：不要猜 token 交换端点
如果当前文档页面没明确给出 exact token URL：
- 留成 `TIKTOK_TOKEN_URL` 可配置
- 要求从当前 TikTok Login Kit token 管理文档再次核实

### 坑 4：redirect URI 不合规会白忙
必须是：
- HTTPS
- 静态
- 已在 TikTok Login Kit 配置里登记
否则授权流程根本起不来。

### 坑 5：先查本机是否已有凭据
不要默认从零建。先搜：
- env
- json
- notes
- 私有目录

## 验证顺序
按这个顺序验最省时间：
1. `.env` 填完
2. OAuth 服务启动成功
3. `/auth/start` 生成正确 TikTok 授权链接
4. 用户授权回调成功
5. `tokens.json` 落地
6. `creator_info/query` 返回可解析数据
7. `video/init` 返回 `publish_id`
8. `PUT upload_url` 成功
9. `status/fetch` 能轮询到结果

## 推荐给主人的最短反馈模板
- 已完成：脚手架已搭好，语法已验
- 缺口：缺 TikTok app 的 client key / secret / redirect URI / token URL
- 下一步：填 `.env` → 授权 → 查 creator info → 上传昨晚视频

## 适用边界
这个 skill 适合“官方 API 最小接入”。
不适合：
- Rube / Composio 集成
- 浏览器自动化上传
- 移动端 SDK 登录
- 已有成熟 TikTok 内部服务的场景
