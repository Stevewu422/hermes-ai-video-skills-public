<!-- Archived from skill: xiaohongshu-cookie-playwright-publish; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: xiaohongshu-cookie-playwright-publish
description: 在 Linux/VPS 上用浏览器 cookie 文件 + Playwright 稳定发布小红书图文/视频；适用于 CLI 二维码登录不稳、真人验证频繁、但已有可用浏览器会话的场景。
tags: [xiaohongshu, xhs, playwright, cookies, publishing, social-media]
version: 1.0
---

# Xiaohongshu Cookie + Playwright Publish

## 何时使用

当用户要发布小红书内容，且出现以下任一情况时使用：
- `xhs login --qrcode` 卡住、超时、或触发 `verification_required`
- 远程桌面/二维码路线不稳定，但机器上已有可用浏览器登录会话
- `xiaohongshu-cli` 不适合当前目标（尤其是视频发布）
- 需要在无桌面/低干预环境中稳定完成发布与回查

## 核心结论

不要把“扫码登录成功”当目标。
真正稳定的生产路线是：
1. 从现成浏览器会话提取 cookie
2. 生成 `~/.openclaw/secrets/xiaohongshu.json`
3. 用 Playwright 直接打开 `https://creator.xiaohongshu.com/publish/publish`
4. 先跑 draft
5. 再 publish
6. 最后回查 creator 后台“最新笔记”是否出现目标标题

## 已验证有效的关键 cookie

通常至少需要这些键：
- `a1`
- `web_session`
- `webId`
- `websectiga`
- `access-token-creator.xiaohongshu.com`
- `galaxy_creator_session_id`
- `x-user-id-creator.xiaohongshu.com`

## 本机已验证路径

浏览器 cookie SQLite 常见位置（Camoufox/Firefox 系）：
- `/root/.camoufox/<profile>/cookies.sqlite`

最终 cookie JSON：
- `~/.openclaw/secrets/xiaohongshu.json`

shared-skills 仓库脚本：
- `skills/xiaohongshu-publisher/scripts/xhs-publish-long`
- `skills/xiaohongshu-publisher/scripts/xhs-publish-video`

当前该 skill 目录支持：
- `.env` / `.env.example`
- `XHS_COOKIE_PATH`
- 视频脚本的本地文件类型预检查（会先拦 `.json` 等非视频输入）

## 标准流程

### 1. 确认 shared-skills 已更新
```bash
git -C /root/.openclaw/workspace/openclaw-shared-skills pull --ff-only
```

### 2. 从浏览器 cookie 库导出小红书 cookie

注意：浏览器运行时 SQLite 常被锁，先复制到 `/tmp` 再读。

```bash
cp /root/.camoufox/<profile>/cookies.sqlite /tmp/xhs_cookies.sqlite
python3 - <<'PY'
import sqlite3, json, os
from pathlib import Path
src=Path('/tmp/xhs_cookies.sqlite')
out=Path('/root/.openclaw/secrets/xiaohongshu.json')
keys=[
 'a1','web_session','webId','websectiga',
 'access-token-creator.xiaohongshu.com',
 'galaxy_creator_session_id',
 'x-user-id-creator.xiaohongshu.com'
]
conn=sqlite3.connect(src)
cur=conn.cursor()
rows=cur.execute("select name, value, host from moz_cookies where host like '%xiaohongshu.com%'").fetchall()
conn.close()
data={}
for name,value,host in rows:
    if name in keys and value:
        data[name]=value
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(data, indent=2))
os.chmod(out,0o600)
print('cookie_keys', sorted(data))
print('cookie_count', len(data))
print('out', out)
PY
```

### 3. 准备 skill 目录下的 `.env`

如果需要固定 cookie 路径：
```bash
cat > /root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/.env <<'EOF'
XHS_COOKIE_PATH=/root/.openclaw/secrets/xiaohongshu.json
XHS_UNSUPPORTED_DOCUMENT_TYPE=.json
XHS_SUPPORTED_DOCUMENT_TYPES=.docx,.log,.md,.pdf,.pptx,.txt,.xlsx,.zip
XHS_UNSUPPORTED_DOCUMENT_TYPE_MESSAGE="Unsupported document type '.json'. Supported types: .docx, .log, .md, .pdf, .pptx, .txt, .xlsx, .zip"
EOF
```

### 4. 先跑视频 draft

```bash
python3 /root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video /path/to/video.mp4 "标题" "正文"
```

成功标志：
- 输出 `video_draft_ready https://creator.xiaohongshu.com/publish/publish`

### 5. 再跑正式 publish

```bash
python3 /root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video /path/to/video.mp4 "标题" "正文" --publish
```

成功标志：
- 输出 `video_publish_attempted https://creator.xiaohongshu.com/publish/publish`

### 6. 回查 creator 后台首页 / 笔记管理

不要只信 `publish_attempted`。要再回查“最新笔记 / 笔记管理”。当前本机 `xhs-publish-video` 已加入发布后回查逻辑：

```bash
python3 /root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video \
  /path/to/video.mp4 "标题" "正文" --publish
```

成功时除保留旧输出：
```text
video_publish_attempted https://creator.xiaohongshu.com/...
```
还会额外输出一行 JSON，关键字段：
```json
{
  "platform": "xiaohongshu",
  "status": "success | submitted_unverified | failed",
  "verified": true,
  "creator_url": "https://creator.xiaohongshu.com/new/note-manager",
  "latest_notes": [{"title":"...","published_at":"..."}],
  "link": null
}
```

只做后台回查、不发布/不重复发帖：
```bash
python3 /root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video \
  /path/to/video.mp4 "目标标题" "verify only" --verify-only
```

核验方式：
- 搜索目标标题是否出现在 `latest_notes` 或“笔记管理”前几条；
- `verified=true` 才能对外报“小红书已在后台列表出现”；
- 当前 creator headless DOM 不稳定暴露公开 note permalink，所以 `link` 可能仍为 null，不能编造直链。


## 常见坑点

### 1. 发布按钮点到但仍不入笔记管理：抓真实接口

不要只看页面是否停在编辑页，也不要只判断按钮是否可点。发布小红书视频时必须监听/保存提交接口响应，尤其是：

```text
https://edith.xiaohongshu.com/web_api/sns/v2/note
```

实测当平台拒绝发笔记时，页面可能仍停留在发布编辑页，DOM 文本只显示“遇到问题”，但接口会给出真实原因：

```json
{"result":-9136,"success":false,"msg":"因违反社区规范禁止发笔记","can_show_err_msg_to_user":true,"need_retry":false}
```

处理原则：
- `success=false` 且 `need_retry=false` 时，停止自动重试；继续点发布没有意义；
- 报告为“平台/账号/内容被小红书社区规范拦截”，不是上传失败、按钮没点到或脚本误判；
- 仍需回查 `https://creator.xiaohongshu.com/new/note-manager`，只有目标标题出现且 `verified=true` 才能说发布成功；
- 若用户要继续排查，下一步用可视浏览器确认账号是否被限制发笔记，或改用极短无敏感文案/测试视频区分账号级限制与内容触发。

参考细节：`references/xhs-publish-community-block-9136.md`

### 2. 账号限制修复后再发：用接口成功 + 后台出现双确认

当用户确认“社区规范禁止发笔记”等账号/平台限制已修复后，可以重新发布同一视频。成功时优先抓取提交接口：

```text
https://edith.xiaohongshu.com/web_api/sns/v2/note
```

成功返回通常包含：

```json
{"success":true,"result":0,"data":{"id":"..."},"share_link":"https://www.xiaohongshu.com/discovery/item/..."}
```

对外确认发布成功必须同时做两件事：
- 报告 `share_link` / `data.id`；
- 回查 `https://creator.xiaohongshu.com/new/note-manager`，确认目标标题已出现在最新笔记中。

注意：小红书公开网页链接可能在未登录、风控或审核期间显示 404/要求 App 扫码；只要 `edith` 返回 `success=true/result=0` 且创作后台已出现目标笔记，就可以确认发布完成，但要如实说明公开链接展示可能受限。

参考细节：`references/xhs-publish-success-link-and-verification.md`

### 3. `xhs login --qrcode` 成功扫码但仍失败
常见日志：
- `verification_required`
- `Captcha required: type=120`

结论：
- 这是被风控拦到真人验证
- 不要继续在二维码链路上硬耗
- 直接切 cookie 文件路线

### 2. 远程桌面有时黑屏/空桌面
- 不要把 noVNC 可见性当成主阻塞
- 目标是发布成功，不是把登录 UI 展示得多漂亮
- 能直接提 cookie 就直接提 cookie

### 3. SQLite 被锁
报错：
- `sqlite3.OperationalError: database is locked`

处理：
- 先 `cp cookies.sqlite /tmp/...` 再读

### 4. `.json` 被当成视频上传
现在视频脚本已加本地预检查：
- `.json` 会直接报明确错误
- 非视频扩展名会在本地拦截，不再等平台报错

### 5. `xhs whoami` 未认证不代表浏览器会话不可救
- CLI 自己的 cookie 存储可能为空
- 但浏览器真实会话 cookie 仍可能有效
- 优先检查浏览器 cookie 库，不要只看 CLI 提示

## Repo / Skill 学习与审查

当用户让你“下载学习”一个小红书发布 repo/skill 时，不要只读 README，也不要直接真实发布。按 `references/xhs-publisher-repo-review-checklist.md` 做无副作用验证：clone/update、核 GitHub 可见性、检查 README/SKILL/docs/scripts/requirements、编译脚本、安装依赖、跑 usage dry-run，并把 stale path、未读 `.env`、缺少发布后验证等问题列为后续改进。

## 验证清单

发布前：
- [ ] `~/.openclaw/secrets/xiaohongshu.json` 已生成
- [ ] 至少 7 个关键 cookie 键齐
- [ ] 视频文件存在且扩展名正确
- [ ] 先跑 draft 成功
- [ ] 优先使用维护中的 shared-skill 脚本：`/root/.openclaw/workspace/openclaw-shared-skills/skills/xiaohongshu-publisher/scripts/xhs-publish-video`；独立 repo 副本可能较旧，只打印 `video_publish_attempted`，不代表已发布

发布后：
- [ ] 必须捕获并保存 `edith.xiaohongshu.com/web_api/sns/v2/note` 响应；不能只看页面停留或脚本输出
- [ ] `edith.xiaohongshu.com/web_api/sns/v2/note` 返回 `success=true` / `result=0`，或若失败则记录 `result/msg/need_retry`
- [ ] `share_link` / `data.id` 已保存；公开网页 404 时不要伪造其他链接，说明可能需 App/登录/过审后查看
- [ ] creator 后台“笔记管理”出现目标标题
- [ ] 如需更强验证，再补截图或二次查询

参考：`references/xhs-publish-response-capture-and-stale-repo.md` 记录了 `video_publish_attempted` 误导、旧 repo 脚本遗漏接口捕获、以及 `-9136` 平台拦截的复现与处理口径。

## 经验原则

- 登录不是目标，发布成功才是目标
- CLI/二维码路线不稳时，要尽快切到 cookie 文件路线
- 先 draft，再 publish
- publish 后必须回查，不只信脚本打印
- 公开链接可用性不是唯一成功标准；小红书 `share_link` 网页端可能 404，但提交接口成功且后台列表出现即可确认发布完成
