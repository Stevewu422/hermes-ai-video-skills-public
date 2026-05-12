<!-- Archived from skill: youtube-then-facebook-x-crosspost; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: youtube-then-facebook-x-crosspost
description: 视频发布默认先上 YouTube，成功后第二步再分发到 Facebook 和 X；二者优先使用“文字内容 + YouTube 链接”。
tags: [youtube, facebook, x, crosspost, social-media, workflow]
version: 1.0
author: Hermes Agent
---

# YouTube -> Facebook/X 二次分发工作流

## 何时使用

当主人要发布一个视频内容，并希望：
1. 先发布到 YouTube
2. 等 YouTube 成功后
3. 再把 Facebook 和 X 作为第二步分发渠道
4. Facebook / X 默认不重复上传原视频，而是发“文字内容 + YouTube 链接”

## 默认顺序

### 第一步：YouTube
先发布 YouTube 视频，拿到：
- video id
- 公开视频链接
- 标题
- 描述

只有在 YouTube 已成功并拿到可访问链接后，才进入第二步。

### 第二步：Facebook
使用文字帖，不重复上传原视频。

推荐格式：
- 正文：视频文案 / 标题 / 简短说明
- 附带 YouTube 链接

本机已验证入口：
```bash
python3 /root/.hermes/private_tasks/coco/facebook_page_publish.py text "正文" --link "https://www.youtube.com/watch?v=<VIDEO_ID>"
```

### 第三步：X
使用文字帖，不重复上传原视频。

推荐格式：
- 1 句主文案
- 1 个 YouTube 链接
- 默认不带多余长解释

当前已验证方向：
- 优先用文本发帖 helper
- 发帖内容使用“文案 + YouTube 链接”

## 推荐文案结构

### Facebook
```text
日本的樱花开了
https://www.youtube.com/watch?v=<VIDEO_ID>
```

也可以更自然一点：
```text
日本的樱花开了。
刚发到 YouTube，点这里看完整视频：
https://www.youtube.com/watch?v=<VIDEO_ID>
```

### X
```text
日本的樱花开了
https://www.youtube.com/watch?v=<VIDEO_ID>
```

若字数允许，可加极短引导：
```text
日本的樱花开了。
完整视频：
https://www.youtube.com/watch?v=<VIDEO_ID>
```

## 执行规则

1. 没有 YouTube 成功链接时，不要先发 Facebook/X
2. Facebook/X 第二步默认走“文字 + YouTube 链接”
3. 除非主人明确要求，否则不优先重复上传原视频到 Facebook/X
4. 对外发帖仍属于外发动作；若是首次文案或敏感内容，先给主人确认草稿
5. 若主人直接说“继续发”或“按上次流程发”，默认就是这条顺序

## 本机已知可复用能力

### YouTube
- 本机已有 YouTube 上传环境
- 发布成功后应返回视频链接

### Facebook
- 已验证本地脚本：
```bash
python3 /root/.hermes/private_tasks/coco/facebook_page_publish.py text "正文" --link "https://www.youtube.com/watch?v=<VIDEO_ID>"
```

### X
- 当前最稳的是文本发帖
- 与该 workflow 完全兼容，因为第二步本来就只需要“文案 + YouTube 链接”

## 验证方式

### YouTube 成功标准
- 返回公开视频链接
- 该链接可打开

### Facebook 成功标准
- 返回 post id
- 页面可见对应文字帖与 YouTube 链接

### X 成功标准
- 返回 tweet id
- 可生成公开链接：
```text
https://x.com/i/web/status/<tweet_id>
```

## 关键好处

1. YouTube 做主内容承载
2. Facebook/X 只负责导流，链路更稳
3. 避免同一视频在多个平台重复走大文件上传
4. 文案复用更简单，发布速度更快

## 注意事项

1. 若 YouTube 仍在 processing，不要急着发第二步
2. Facebook/X 第二步优先保持短文案，别塞太多说明
3. 若用户在聊天里贴出 access token，不要回显；用完建议轮换
4. 若主人特别指定“Facebook 也要直接传视频”或“X 要原生视频”，那是另一个流程，不要默认套用本技能

## 一句话默认约定

主人视频发布默认流程：
- 先 YouTube
- 再 Facebook/X
- Facebook/X 默认发文字 + YouTube 链接
