# 小红书发布被社区规范拦截（result=-9136）

## 触发场景

在 Linux/VPS 上使用 cookie + Playwright 打开小红书创作后台发布视频。视频上传成功、标题正文可填写、发布按钮可点击，但点击发布后页面仍停留在编辑页，后台“笔记管理”没有新增目标标题。

## 关键现象

页面文本可能只看到：

```text
遇到问题
...
暂存离开
发布
```

这不足以判断原因。必须监听提交接口响应。

## 真实接口响应

监听到的关键接口：

```text
POST https://edith.xiaohongshu.com/web_api/sns/v2/note
```

真实返回示例：

```json
{
  "result": -9136,
  "success": false,
  "msg": "因违反社区规范禁止发笔记",
  "can_show_err_msg_to_user": true,
  "need_retry": false
}
```

## 判断

这不是：
- 上传失败
- 文件格式问题
- 发布按钮没点到
- headless/Playwright 单纯误判
- 正文过长导致的表单校验失败

而是小红书平台拒绝当前发布请求。可能是账号级限制、内容触发、或平台风控策略。

## 推荐处理

1. 立即停止自动重试，尤其当 `need_retry=false`。
2. 向用户明确报告：平台返回“因违反社区规范禁止发笔记”。
3. 继续回查 `https://creator.xiaohongshu.com/new/note-manager`，目标标题没出现就不能给发布成功结论，也不能编造公开链接。
4. 若用户要求继续排查：
   - 用可视 noVNC 浏览器让用户看页面；
   - 在手机 App/创作中心确认账号是否被限制发笔记；
   - 用极短无敏感文案 + 测试视频试发，区分账号级限制与内容触发；
   - 或换账号/解除限制后再发布。

## Playwright 响应监听片段

```python
api = []

def on_resp(resp):
    u = resp.url
    if '/sns/v2/note' in u or ('publish' in u and 'xiaohongshu' in u):
        txt = ''
        try:
            txt = resp.text()[:1000]
        except Exception as e:
            txt = 'TEXT_ERR ' + repr(e)
        rec = {'status': resp.status, 'url': u, 'text': txt}
        api.append(rec)
        print('API', rec)

page.on('response', on_resp)
```

## 验证标准

发布成功必须同时满足：
- 提交接口没有返回失败；
- 笔记管理前几条能看到目标标题；
- 脚本结果里 `verified=true`。

如果 creator 后台不稳定暴露公开 permalink，`link` 可以是 `null`，但不要伪造直链。
