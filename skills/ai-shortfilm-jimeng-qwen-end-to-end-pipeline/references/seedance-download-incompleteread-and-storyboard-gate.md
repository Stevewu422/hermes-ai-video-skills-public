# Seedance/Jimeng 短视频流水线实战补充：先分镜审批 + 下载 IncompleteRead

## 场景
用户要求用 `ai-shortfilm-jimeng-qwen-end-to-end-pipeline` 给一段企业 AI 组织变革文案生成短视频。过程中用户明确纠正：先写分镜头脚本，再开始生成。

## 工作流修正
当用户说“先写分镜头脚本”时：
1. 停止/暂停任何已经启动的生成进程。
2. 只交付 storyboard.md，包含每段：画面、镜头、氛围、旁白、Seedance/Jimeng prompt。
3. 等用户明确说“开始生成视频 / 继续生成”，再提交生成任务。

## 技术故障
Jimeng 返回成功：
- `submit.code == 10000`
- poll 最终 `status == done`
- `video_url` 非空

但下载 MP4 时 Python 可能报：
```text
http.client.IncompleteRead: IncompleteRead(... bytes read, ... more expected)
```

## 结论
这通常不是生成失败，而是下载阶段网络中断/半截文件。不要立刻重新生成，优先复用已有 `video_url` 重试下载。

## 稳定处理
- 下载写到 `.part` 临时文件。
- 下载完成后 rename 成目标 mp4。
- 用 `ffprobe` 校验：文件存在、大小合理、duration > 4 秒、包含 video stream。
- 已通过校验的 clip 后续重跑时直接跳过，避免浪费额度。
- run log 中若已有 `video_url`，可从日志恢复下载，不必重新提交生成。

## 适用范围
- Seedance/Jimeng/Volcengine video_url 下载
- 多段短片生成流水线
- 后续 Qwen TTS 合成前的 silent mp4 验证
