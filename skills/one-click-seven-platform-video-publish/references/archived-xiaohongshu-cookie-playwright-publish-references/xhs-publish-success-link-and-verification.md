# 小红书视频发布成功后的确认口径（2026-05-05 实测）

## 场景

同一条视频此前多次点击发布失败，提交接口返回：

```json
{"result":-9136,"success":false,"msg":"因违反社区规范禁止发笔记","can_show_err_msg_to_user":true,"need_retry":false}
```

用户在小红书侧修复账号/限制后，再次用 cookie + Playwright 发布同一视频成功。

## 关键成功信号

发布提交接口：

```text
https://edith.xiaohongshu.com/web_api/sns/v2/note
```

成功返回示例：

```json
{
  "success": true,
  "result": 0,
  "msg": "",
  "data": {
    "id": "69f9f97d0000000035023ef7",
    "score": 10
  },
  "share_link": "https://www.xiaohongshu.com/discovery/item/69f9f97d0000000035023ef7",
  "business_bind_results": []
}
```

creator 后台回查接口/页面随后应出现目标标题：

```text
https://creator.xiaohongshu.com/new/note-manager
```

后台列表示例：

```json
{
  "display_title": "AI下的新型公司架构",
  "id": "69f9f97d0000000035023ef7",
  "type": "video",
  "video_info": {"duration": 80},
  "time": "2026-05-05 22:06",
  "tab_status": 2,
  "permission_code": 0,
  "permission_msg": ""
}
```

## 对用户汇报口径

可确认发布成功的组合条件：

1. `edith.../sns/v2/note` 返回 `success=true` 且 `result=0`
2. 返回 `data.id` 或 `share_link`
3. 创作后台“笔记管理”出现目标标题
4. 若能从 posted API 取到同一 `id`，再补充类型、时长、发布时间、权限状态

如果公开网页链接打开 404/要求 App 扫码：

- 不要因此改口说发布失败；小红书网页端常有风控/审核/登录展示限制。
- 应明确说明：`发布接口成功 + 创作后台已出现笔记` 可确认发布完成；公开链接可能需 App/登录/过审后查看。
- 仍把 `share_link` 原样给用户用于确认：`https://www.xiaohongshu.com/discovery/item/<note_id>`。

## 踩坑

- 不要只依赖页面跳转或按钮消失判断成功；页面可能仍停留在编辑页。
- 不要只依赖 `video_publish_attempted`。
- `posted` API 输出很长，终端截断会导致 JSON 解析失败；要把完整响应写文件，或直接从 `edith` 成功响应取 `share_link` 和 `data.id`。
- 若同一标题存在多条，按发布时间最新/`data.id` 精确匹配。
