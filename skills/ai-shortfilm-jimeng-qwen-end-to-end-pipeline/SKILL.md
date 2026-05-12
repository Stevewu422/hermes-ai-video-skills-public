---
name: ai-shortfilm-jimeng-qwen-end-to-end-pipeline
description: 用分镜脚本驱动 Jimeng 逐段生成短片，再用 Qwen TTS 做中文旁白，逐段合成、全片拼接、加字幕并一键发布到多平台的完整复用流程。
tags: [ai-video, jimeng, qwen-tts, ffmpeg, storyboard, publishing, shortfilm]
version: 1.0
author: Hermes Agent
---

# AI 短片完整生产流水线（分镜 → Jimeng → Qwen → 合成 → 拼接 → 发布）

## 何时使用

适用于主人要做这类内容时：
- AI 剧情短片
- 多分镜、连续 clip 叙事
- 竖版短视频（9:16）
- 先生成无声画面，再补中文旁白
- 最后做整片拼接并多平台发布

典型目标：
- 8 段左右剧情 clip
- 每段约 10 秒
- 统一中文男声或女声旁白
- 最终导出可直接发布的 MP4

## 结论先说

这条链路最稳的做法是：
1. 先写完整分镜头脚本
2. 再把每段 prompt 拆开单独落文件
3. Jimeng 严格串行生成每个 clip，不并发
4. Qwen TTS 逐段做“短文案试音”，先测时长再贴视频
5. 每段先单独合成带声版，确认没问题后再做总拼接
6. 总拼接前，必要时只微调后半段音频，不动画面长度
7. 最后再统一加片头/片尾字幕并一键发布

一句话：
先把“每一段”做稳，再做“全片”，最后再做“发布”。

## 目录建议

建议每个项目单独一个输出目录，例如：

```bash
/root/.hermes/private_tasks/coco/jimeng_storyboard_out/
```

推荐文件组织：
- `*_storyboard.md`：总分镜脚本
- `*_clip1_prompt.txt` ~ `*_clipN_prompt.txt`：每段 prompt
- `*_clip1.mp4` ~ `*_clipN.mp4`：Jimeng 原始无声视频
- `*_clip1_tts.wav/mp3`：Qwen 原始语音
- `*_clip1_with_qwen.mp4`：逐段带声版
- `*_full_1toN.mp4`：全片拼接版
- `*_full_1toN_titled.mp4`：带片头/片尾字幕发布版
- `publish_result_*.json/md`：发布结果记录

## 第 1 步：写分镜头脚本

### 目标
先把整条片子的剧情结构定清楚，而不是边生成边想。

### 主人明确说“先写分镜”时的执行纪律
如果主人在视频任务中补充或纠正“你先写分镜头脚本 / 先不要生成 / 先给脚本”，必须立刻停止或暂停任何已启动的生成进程，只交付可审阅的 storyboard，不继续跑 Jimeng/Seedance。等主人明确说“继续生成 / 开始生成视频”后，再按已确认分镜串行提交。

分镜脚本应同时包含：
- Clip 编号
- 目标时长
- 画面内容
- 镜头运动
- 氛围/情绪
- 旁白文案
- Seedance/Jimeng 执行 prompt

### 推荐结构
每段至少写清：
- Clip 编号
- 画面内容
- 镜头运动
- 情绪/氛围
- 主要视觉元素
- 旁白文案（可先写长版）
- 时长目标（例如 10 秒）

### 推荐模板

```markdown
# 片名
替我活一天

## Clip 1
- 目标时长：10 秒
- 画面：...
- 镜头：...
- 氛围：...
- Jimeng prompt：...
- 旁白长版：...
- 旁白短版候选：...

## Clip 2
...
```

### 实战经验
- 先把整片的 narrative arc 定好：开头、推进、转折、结尾
- 旁白一开始可以写成长版，但真正交给 TTS 之前一定要再压缩
- 如果用户要“手机里看起来正常”，默认优先按 9:16 来写镜头构图
- 新增实战结论：如果先用了第三方 `text-storyboard` skill 做创意分镜，要注意它默认按 `15秒/clip` 设计；而我们当前 Jimeng 3.0 Pro 的稳定生产链更适合 `10秒/clip`。因此推荐采用两层结构：
  1. `文字分镜母稿`：保留创意完整性，按 15 秒把动作、镜头、光影、声音写饱。
  2. `Jimeng执行稿`：再压缩成 10 秒可生成 prompt，只保留最关键的视觉动作链和情绪锚点。
- 一句话：`text-storyboard` 更像创意母稿，不要直接把它原样当 Jimeng 最终执行 prompt。

## 第 2 步：Jimeng 逐段生成视频

### 2.0 先做一次“文字分镜母稿 → Jimeng执行稿”压缩
如果上游已经有一版偏文学/导演化的长分镜（尤其是来自 `text-storyboard` 这类 15 秒模板），不要直接拿去生成。先压成：
- 一段只保留 1 个核心戏剧动作
- 1~2 个明确镜头运动
- 1 组明确光影和场景信息
- 去掉过多台词、抽象解释、并行事件

推荐压缩规则：
1. 一段只保留一个最强画面目标
2. 每段不超过一个主要情绪转折
3. 尽量避免“同一段里既有室内夜戏又有室外白天”这种跨场景跳切
4. 把复杂的 15 秒母稿拆成更适合 10 秒生成的单一场景

### 必须遵守
Jimeng 生成必须严格串行。

不要并发。 


### 原因
实测并发会命中限流，典型错误：
- HTTP 429
- code=50430
- Request Has Reached API Concurrent Limit, Please Try Later

### 推荐参数
- 比例：`9:16`
- 帧数：`241`（约 10 秒）
- 若需要略长一档：`289` 帧（实测约 12.042 秒）
- 输出通常约：`1088x1920`，`24fps`

### 重要新增结论：当前这条 Jimeng 3.0 Pro 链路不是 15 秒制，而是“10 秒稳态 + 12 秒扩展态”
本轮实测新增一个很关键的边界：

- 脚本层默认只暴露：
  - `121` 帧 = 5 秒
  - `241` 帧 = 10 秒
- 但直接绕过脚本打真实 API 后，后端实际接受的 `frames` 范围是：
  - `[73, 289]`

#### 已验证结果
- `361` 帧（试图做 15 秒）会被后端拒绝：
  - `Invalid Param: x2v pipeline: frames should be [73, 289]`
- `289` 帧可以成功提交、成功出片
- `289` 帧实测成片参数：
  - 时长：`12.041667s`
  - 帧数：`289`
  - 分辨率：`1088x1920`
  - 帧率：`24fps`
  - 只有 `video`，无 `audio`

#### 执行建议
- 默认仍以 `241` 帧（10 秒）为主，最稳。
- 如果某一段分镜明显装不下 10 秒，但又不值得拆成两段，可升到 `289` 帧（约 12 秒）。
- 不要再按 15 秒设计 Jimeng 单段成片；当前这条链路的上限更接近 12 秒，而不是 15 秒。

#### 对 production 的意义
后续做小说改编短片时：
- 创意层可以先写 15 秒文字分镜
- 执行层落地到 Jimeng 时，要压成：
  - 10 秒版（241 帧）
  - 或 12 秒版（289 帧）
- 不要把 text-storyboard skill 的 15 秒默认值直接原样拿去跑 Jimeng

### 标准命令模板

```bash
set -a
source /root/.openclaw/secrets/volcengine.env
set +a
python3 /root/.hermes/skills/openclaw-shared/content-mint-scripts/scripts/jimeng_video_v30_pro.py \
  --prompt "$(cat /path/to/clip_prompt.txt)" \
  --frames 241 \
  --aspect-ratio 9:16 \
  --poll \
  --poll-interval 5 \
  --poll-timeout 900 > /path/to/clip_run.log 2>&1
```

### 每段做完必须验证
- `status == done`
- `video_url` 非空
- 文件能成功下载
- 时长、分辨率、帧率符合预期
- 没有音轨（这是正常现象）

### 验证命令

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,r_frame_rate -of json clip.mp4
```

### 已验证经验
- Jimeng 3.0 Pro 生成的是无声视频，不要误说它自带音频
- 10 秒竖版实测通常约为：
  - 时长：`10.04s`
  - 分辨率：`1088x1920`
  - 帧率：`24fps`

## 第 3 步：Qwen 逐段生成音频

### 核心原则
不要直接把长文案硬塞给 TTS。

要先“短文案试音”。

### 正确顺序
1. 先拿到真实视频时长
2. 写一版短旁白
3. 生成 Qwen 原始语音
4. 再测语音时长
5. 再决定：
   - 缩文案重生
   - 轻微加速
   - 补尾静音

### 推荐目标
- 最理想：原始语音落在 `9.9s ~ 10.3s`
- 可接受：`10.3s ~ 12.3s`，再轻微加速压回视频时长
- 超过太多就优先缩文案重生

### 先对画面，再写旁白（新增实战结论，强烈推荐）
不要只根据小说原文或最初 storyboard 直接写旁白。

更稳的顺序是：
1. 先让 Jimeng 出视频
2. 抽 3~4 张关键帧（例如第 1/4/7/10 秒）
3. 看实际画面到底生成了什么
4. 再写“贴画面”的旁白，而不是只写“贴原著”的旁白

原因：
- AI 视频经常不会 100% 忠实复现 prompt
- 角色人数、动作、光线、屋内外状态，都会和最初设想有偏差
- 旁白如果太强调原文设定、却没贴住实际画面，观感会明显出戏

#### 推荐诊断方法
- 用 ffmpeg 抽帧：
```bash
ffmpeg -y -ss 1  -i clip.mp4 -frames:v 1 clip_t01.jpg
ffmpeg -y -ss 4  -i clip.mp4 -frames:v 1 clip_t04.jpg
ffmpeg -y -ss 7  -i clip.mp4 -frames:v 1 clip_t07.jpg
ffmpeg -y -ss 10 -i clip.mp4 -frames:v 1 clip_t10.jpg
```
- 再用 vision 工具判断：
  - 画面里到底有几个人
  - 是否真是夜景/室内/外景
  - 有没有关键道具（旧棉被、裂墙、灯火等）
  - 更适合配“处境旁白”还是“命运旁白”

#### 已验证经验
在《凡人修仙传》第一章 clip1 里：
- 原始旁白更强调“韩立、二愣子、山边小村、命运开端”
- 但实际视频画面更像：
  - 破屋夜里
  - 两兄弟挤睡
  - 裂墙、旧被、昏黄灯火
  - 韩立睁着眼睡不着
- 所以后续更贴画面的旁白，应该改成：
  - 少讲抽象命运
  - 多讲眼前处境与夜晚难眠

一句话：
先看视频长什么样，再决定旁白说什么。

### 必须注意
如果当前 Hermes Telegram override 还指向 edge，不能只因为“生成成功”就说这次走的是 Qwen。

真正验证标准：
- 返回里要明确看到 `provider == qwen`

### 推荐做法
- 对“视频配音任务”单次临时强制走 Qwen
- 不要靠默认全局配置猜测

### 已验证经验
- `12.2465s -> 10.042s`，约 `1.2195x`，仍可接受
- `11.6865s -> 10.042s`，约 `1.1638x`，听感稳定
- `9.9265s -> 10.042s`，优先补尾，不要硬变速

### 新增坑位：Qwen 导出的 WAV 可能尾部包损坏，先清洗再合成
本轮新增一个很实用的排障结论：

- 某些 Qwen / DashScope 生成出来的 `wav`，虽然 `ffprobe` 看起来时长正常，
  但在 `ffmpeg` 里做 `atempo + apad + atrim` 合成时，可能报：
  - `Packet corrupt (stream = 0, dts = NOPTS)`
  - `corrupt input packet in stream 0`
- 一旦直接拿这个原始 wav 去做 `apad`，ffmpeg 可能把损坏尾包当成未结束音频，导致输出时长疯狂跑飞到几小时，文件体积异常膨胀。

#### 正确处理顺序
先把原始 wav 按已知真实时长重新裁一遍，生成干净 wav，再做正式合成。

```bash
# 先确认原始音频时长
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 raw.wav

# 按真实时长重封装/清洗，得到 clean.wav
ffmpeg -y -i raw.wav -t 9.92 -c:a pcm_s16le clean.wav

# 再做正式合成
ffmpeg -y -i clip.mp4 -i clean.wav \
  -filter_complex "[1:a]atempo=0.823783,apad=pad_dur=12,atrim=0:12.042[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 128k -shortest clip_with_qwen.mp4
```

#### 判断标准
如果你看到下面任一现象，就优先怀疑原始 wav 尾包有问题：
- ffmpeg 合成时进度条突然从 10 秒跑到几十分钟/几小时
- 输出 mp4 体积远大于正常值
- 日志出现 `Packet corrupt` / `corrupt input packet`

#### 一句话经验
Qwen 原始音频先 `ffprobe`，一旦合成异常，先 `-t 实际时长` 清洗一版 `clean.wav`，再做 `atempo/apad/atrim`。

## 第 4 步：单段视频和音频合在一起

### 目标
先做每段带声版，不要直接跳总拼接。

### 处理规则
- 如果音频比视频长：
  - 算 ratio
  - `ratio <= 1.22` 时可用 `atempo`
  - 超过就优先缩文案重生
- 如果音频比视频短：
  - 小于约 0.3 秒时，优先补尾 `apad + atrim`

### 推荐合成思路
- 保持视频长度不变
- 只调整音频长度贴合视频
- 最终输出统一为：h264 + aac

### 典型命令思路

```bash
ffmpeg -y -i clip.mp4 -i tts.wav \
  -filter_complex "[1:a]atempo=1.16,atrim=0:10.042[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k clip_with_qwen.mp4
```

如果是补尾：

```bash
ffmpeg -y -i clip.mp4 -i tts.wav \
  -filter_complex "[1:a]apad,atrim=0:10.042[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k clip_with_qwen.mp4
```

### 交付前必须验证
- 输出同时有 video + audio
- 总时长与原视频一致
- 没有明显截断
- 没有明显机械变速感

## 第 5 步：逐段 clips 和声音校准

### 目标
不是只把每段做出来，而是让整组片段听起来连续。

### 推荐做法
当 1-3 和 4-8 分批制作时：
- 先确认每段长度完全对齐
- 再只对后半段做人声统一
- 不改画面长度，不动镜头节奏

### 可微调内容
- `volume +/- 0.2 ~ 0.6 dB`
- 极短 `afade in/out`
- 尾部平顺收口

### 已验证经验
对后半段 4-8 统一做轻微音频调整后，可把 `mean_volume` 收敛到同一水平（例如 `-26.5 dB`），总片衔接明显更顺。

### 参考命令

```bash
ffmpeg -y -i input.mp4 \
  -filter_complex "[0:a]volume=+0.3dB,afade=t=in:st=0:d=0.06,afade=t=out:st=9.90:d=0.12[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k output_adj.mp4
```

## 第 6 步：最后所有视频合在一起

### 前提
只有在所有单段都满足以下条件时，才能做总拼接：
- 分辨率一致
- 帧率一致
- 时长结构一致
- 每段都有 video + audio

### 标准拼接命令

```bash
ffmpeg -y \
  -i clip1.mp4 -i clip2.mp4 -i clip3.mp4 -i clip4.mp4 \
  -i clip5.mp4 -i clip6.mp4 -i clip7.mp4 -i clip8.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a][3:v][3:a][4:v][4:a][5:v][5:a][6:v][6:a][7:v][7:a]concat=n=8:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k final.mp4
```

### 已验证经验
如果每段约 `10.042s`，8 段总片时长应约：
- `80.334s`

### 总片验证
- 总时长接近 `单段时长 × 段数`
- 播放时没有断层
- 音量没有突然跳变
- 可直接在 Telegram 原生播放

## 第 6.5 步：加片头/片尾字幕（强烈推荐）

### 适用场景
用户要直接发平台时，建议做一版发布版：
- 片头：标题
- 片尾：结束字样

### 推荐样式
- 白字
- 深色描边
- 半透明底框
- 片头在前 2~3 秒出现
- 片尾在最后约 3 秒出现

### 推荐内容
- 片头：片名
- 片尾：完

## 第 7 步：一键发布

### 推荐顺序
先把发布版成片准备好，再一次性发多平台。

### 发布前准备
- 最终视频路径固定
- 标题统一
- 描述统一
- 隐私级别按平台要求设置
- 记录每个平台的返回结果

### 已验证平台路线
- YouTube：可成功拿直链
- TikTok：可成功提交，可能先 under review
- 小红书：可成功尝试发布
- 抖音：可提交成功，但不一定当场拿公开链接
- Instagram：token 失效时会失败
- 微信视频号：网页自动化链路可用，但最终发布阶段要重点盯声明/描述/按钮状态

### 结果汇报格式建议
每个平台至少返回：
- 平台名
- 状态
- 直链（如果有）
- 失败原因（如果失败）

### 实战经验
- 发布问题和视频生产问题分开处理，不要混在一起排障
- 抖音/TikTok 若 profile 被旧 Chromium 占用，会导致发布失败
- 微信视频号不是“完全没跑”就算失败；要区分：
  - 是否进入发布页
  - 是否上传完成
  - 是否卡在最终发布

## 推荐整片工作流（最稳版本）

1. 写完整分镜脚本
2. 为每个 clip 落独立 prompt 文件
3. Jimeng 严格串行生成 Clip 1..N
4. 下载并验证每个无声视频
5. 为每个 clip 写短版旁白文案
6. Qwen 逐段试音并测时长
7. 每段单独合成带声版
8. 必要时统一后半段音频
9. 把 1..N 全部拼接成总片
10. 加片头/片尾字幕做发布版
11. 一键发布到各平台
12. 汇总结果：成功平台、链接、失败原因

## 常见坑

补充参考：本 skill 还包含会话实战记录 `references/seedance-download-incompleteread-and-storyboard-gate.md`，记录了“主人要求先分镜时必须暂停生成”和 `IncompleteRead` 半截 MP4 下载重试方案。

### 坑 1：Jimeng 并发
错法：
- 同时跑多个 clip

后果：
- 429
- 50430
- 并发限流

正解：
- 严格串行，一次一个 clip

### 坑 2：把“生成出音频”误判成“用了 Qwen”
错法：
- 只看音频文件生成成功

正解：
- 看返回里的 provider 是否明确为 qwen

### 坑 3：一开始就写太长旁白
错法：
- 长文案 + 大幅倍速压缩

正解：
- 先写短版
- 先测原始时长
- 再决定缩文案/加速/补尾

### 坑 4：先拼接总片再修单段
错法：
- 总片出来后才发现某一段音量跳、时长不对

正解：
- 每段先 individually 验收
- 总片只做最后组合

### 坑 5：为了统一节奏去动画面
错法：
- 随便改镜头长度、裁画面

正解：
- 优先只动音频层
- 保留已被用户认可的镜头节奏

### 坑 6：发布问题和生产问题混排
正解：
- 视频先成片、先验收
- 发布再单独处理平台问题

### 坑 7：Jimeng 单段 MP4 看起来正常，但 FFmpeg 二次合成时突然报 H.264/NAL 解码错误
新增实战结论：有些 Jimeng 成片会出现这种很诡异的情况：
- `ffprobe` 能读到正常时长/分辨率
- 抽关键帧也能成功
- 但在真正做 `视频 + 音频` 二次合成时，FFmpeg 可能突然报一串：
  - `Invalid NAL unit size`
  - `Error splitting the input into NAL units`
  - `Error while decoding stream #0:0`
- 然后导致输出只合成出前面几秒，最终 MP4 时长严重偏短。

#### 更稳的处理方法
1. 不要先假设任务彻底失败。
2. 先用保存下来的 submit/poll 结果 JSON 取最终 `video_url`。
3. 把这条无声视频重新下载成一个新文件，例如：
```bash
python3 - <<'PY'
import json, urllib.request
from pathlib import Path
p = Path('/path/to/clip_submit_result.json')
out = Path('/path/to/clip_redownload.mp4')
obj = json.loads(p.read_text())
url = obj['poll'][-1]['data']['video_url']
req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=300) as r:
    out.write_bytes(r.read())
print(out)
PY
```
4. 先验证这个重下文件是否能完整解码：
```bash
ffmpeg -v error -i /path/to/clip_redownload.mp4 -f null -
```
5. 再用这个 `clip_redownload.mp4` 重新跑配音合成。
6. 合成成功后，再 `ffprobe` 核验最终带声版时长是否恢复正常（例如重新回到 `12.042s`）。

#### 一句话经验
- `ffprobe 正常` 不代表 `FFmpeg 二次重编码一定稳定`。
- 一旦二次合成时出现大串 NAL decode 错误，优先“按最终 video_url 重下一份 silent clip 再合成”，比盲目重复跑整条生成链更省时间。

## 修订与聊天交付新增经验

更多细节见：`references/telegram-delivery-and-custom-voice-revision.md`。

### 1. 用户要求“先写分镜”时，立即停止生成动作
如果已经启动了生成进程，而用户纠正“你先写分镜头脚本”，应立即停止后台生成，先输出完整 storyboard。后续只有在用户明确说“开始生成 / 继续生成”时，再调用 Seedance/Jimeng。

### 2. Telegram 直发大视频要准备预览版
原片约 50MB+ 时，Telegram media 直发可能失败并提示 `Request Entity Too Large`。不要反复重发同一个原片；应立即导出聊天预览版：

```bash
ffmpeg -y -i final.mp4 \
  -c:v libx264 -preset medium -crf 27 \
  -vf 'scale=720:1280' \
  -c:a aac -b:a 96k \
  final_tg.mp4
```

交付策略：
- 聊天内先发 `final_tg.mp4` 预览版。
- 保留 `final.mp4` 原片路径，用于发布、直链或后续交付。

### 3. customed / 我的声音修订
当用户要求“把第 2-8 段配音改成 customed 我自己的声音”时：
1. 先调用 Qwen voice clone list，确认已有 clone voice 和 `target_model`。
2. 合成时用 clone 模型，例如 `qwen3-tts-vc-2026-01-22` + clone voice ID。
3. 不要只靠 `instructions` 把普通女声/官方音色硬改成“主人自己的声音”。
4. 只重生指定片段音频并重新合成，复用已验证 silent clips，避免浪费视频生成额度。

### 4. 单段竖屏修订
如果用户指出“第一段视频要做成符合竖屏模式”，不要只重新压缩或裁剪旧片。优先重新生成第 1 段 silent clip，并在 prompt 中明确：
- `Strict vertical smartphone video composition`
- `9:16 portrait frame`
- `no horizontal letterboxing`
- `subjects centered in the vertical safe area`

### 5. Jimeng 下载完整性
即使 Jimeng 已返回 `status: done` 和 `video_url`，下载阶段仍可能出现 `IncompleteRead`。下载应写入 `.part` 临时文件，失败重试；成功后用 `ffprobe` 校验 video stream 和时长，再视为完成。

## 交付前核验清单

### 单段 clip
- [ ] 视频时长已确认
- [ ] 音频时长已确认
- [ ] 最终 MP4 同时有 video + audio
- [ ] 时长与视频原长一致
- [ ] 听感自然

### 总片
- [ ] 所有 clip 分辨率一致
- [ ] 所有 clip 帧率一致
- [ ] 拼接成功
- [ ] 总时长正确
- [ ] 片头/片尾已加
- [ ] 可直接播放

### 发布
- [ ] 标题已确认
- [ ] 描述已确认
- [ ] 平台结果已记录
- [ ] 成功平台有直链
- [ ] 失败平台有原因

## 最短执行版话术

```text
我会按这条稳定流程来做：
先写完整分镜，再把每段 Jimeng 串行生成；
然后逐段用 Qwen 做短文案试音，单段合成带声版；
必要时统一后半段音频，再总拼接、加片头片尾，最后一键发布并回你各平台结果。
```

## 参考技能
- volc-jimeng-video-v30-pro
- hermes-qwen-tts-integration
- xiaohongshu / TikTok / YouTube / 微信视频号相关发布技能

## 已验证适合复用的任务类型
- 8 段剧情短片
- AI 叙事短视频
- 竖版连续分镜内容
- 先无声生成、后配中文旁白的成片流程
