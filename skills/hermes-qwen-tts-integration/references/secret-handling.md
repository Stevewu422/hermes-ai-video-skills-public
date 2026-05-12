# DashScope Secret Handling

结论：不要把真实 DASHSCOPE_API_KEY 写入 skill、git 仓库或聊天记录。

安全边界：
- 允许写入：~/.hermes/.env
- 不允许写入：SKILL.md、references/、scripts/ 中的明文 secret

推荐流程：
1. 在阿里云新加坡区创建新 key
2. 本机写入 ~/.hermes/.env
3. 只向代理确认“已更新 key”
4. 用 qwen_tts_smoketest.sh 做真实联调

若聊天里出现明文 key：
- 视为泄露
- 立即删除/吊销旧 key
- 重新签发新 key
