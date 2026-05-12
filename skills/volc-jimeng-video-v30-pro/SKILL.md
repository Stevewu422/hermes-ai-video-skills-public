---
name: volc-jimeng-video-v30-pro
description: 用本机现成脚本 scripts/jimeng_video_v30_pro.py 调用火山引擎即梦视频3.0 Pro（jimeng_ti2v_v30_pro）生成视频；优先复用 /root/.openclaw/secrets/volcengine.env，不走 Dreamina CLI 登录流。
---

# Volc Jimeng Video 3.0 Pro

适用场景：
- 用户说“用之前的 Jimeng 方式处理”
- 用户明确指定 `jimeng_video_v30_pro.py`
- 需要火山引擎 Visual API 的即梦视频 3.0 Pro 文生视频/首帧图生视频
- Dreamina CLI 登录流不可用或用户明确不要走那套

## 关键结论

1. 这条链路使用的是 Volcengine Visual API，不是 Dreamina CLI。
2. 复用本机密钥文件：
   - `/root/.openclaw/secrets/volcengine.env`
3. 复用本机脚本：
   - `/root/.hermes/skills/openclaw-shared/content-mint-scripts/scripts/jimeng_video_v30_pro.py`
4. 当前 req_key 固定为：
   - `jimeng_ti2v_v30_pro`
5. 官方 3.0 Pro 接口本身是无声视频接口；如果用户要声音，走后处理配音/配乐，不要声称 API 原生带音频。

## 先做这 3 个检查

### 1) 读技能与脚本
先加载：
- `content-mint-scripts`
- linked file: `scripts/jimeng_video_v30_pro.py`

### 2) 确认密钥文件存在
```bash
read /root/.openclaw/secrets/volcengine.env
```

文件里通常兼容多组变量名，脚本实际会优先读取：
- `VOLC_ACCESS_KEY_ID`
- `VOLC_SECRET_ACCESS_KEY`
- 也兼容：
  - `VOLCENGINE_ACCESS_KEY`
  - `VOLCENGINE_SECRET_KEY`
  - `VOLC_ACCESS_KEY`
  - `VOLC_SECRET_KEY`

### 3) 确认脚本可启动
```bash
python3 /root/.hermes/skills/openclaw-shared/content-mint-scripts/scripts/jimeng_video_v30_pro.py --help
```

## 官方能力边界（已核实）

依据火山官方文档 `即梦AI-视频生成3.0 Pro-接口文档`：
- 接口：`https://visual.volcengineapi.com`
- Action：`CVSync2AsyncSubmitTask`
- Version：`2022-08-31`
- req_key：`jimeng_ti2v_v30_pro`
- 支持：
  - 文生视频：`prompt`
  - 图生视频首帧：`binary_data_base64` 或 `image_urls` + `prompt`
- 帧数：
  - `121` = 5 秒
  - `241` = 10 秒
- 比例：
  - `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, `21:9`
- **没有 audio_url / voice / bgm / music 参数**

结论：
- 3.0 Pro 默认输出 silent video
- 如果用户要声音，必须后处理

## 标准提交命令

### 文生视频
```bash
set -a
source /root/.openclaw/secrets/volcengine.env
set +a
python3 /root/.hermes/skills/openclaw-shared/content-mint-scripts/scripts/jimeng_video_v30_pro.py \
  --prompt 'YOUR_PROMPT' \
  --frames 241 \
  --aspect-ratio 16:9 \
  --poll \
  --poll-interval 5 \
  --poll-timeout 900
```

### 首帧图生视频
```bash
set -a
source /root/.openclaw/secrets/volcengine.env
set +a
python3 /root/.hermes/skills/openclaw-shared/content-mint-scripts/scripts/jimeng_video_v30_pro.py \
  --prompt 'YOUR_PROMPT' \
  --image /absolute/path/to/frame.png \
  --frames 241 \
  --poll
```

## 成功判定标准

不要只看 exit code。
必须检查：
- `submit.code == 10000`
- `submit.data.task_id` 存在
- 轮询结果里最终 `status == done`
- `video_url` 非空

实际成功示例字段：
- `task_id`
- `request_id`
- `status: done`
- `video_url`

## 下载与交付

基础下载：
```bash
curl -L --fail --silent --show-error 'VIDEO_URL' -o /tmp/output.mp4
stat -c '%n %s bytes' /tmp/output.mp4
file -b /tmp/output.mp4
```

### 下载必须防 `IncompleteRead` / 半截 MP4
实战新增：Jimeng/Seedance 已返回 `status=done` 和 `video_url` 后，下载阶段仍可能因网络中断报：
- `http.client.IncompleteRead: IncompleteRead(... bytes read, ... more expected)`

这不是生成失败，而是下载不完整。不要重新跑生成任务浪费额度，优先按同一个 `video_url` 重试下载，并在每次下载后做 MP4 有效性校验。

推荐 Python 下载重试骨架：
```python
import time, urllib.request, subprocess
from pathlib import Path

def valid_mp4(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 1_000_000:
        return False
    try:
        subprocess.check_call([
            'ffprobe','-v','error','-show_entries',
            'format=duration:stream=codec_type','-of','json',str(path)
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False

def download_with_retries(url: str, out_mp4: Path, attempts: int = 5):
    tmp = out_mp4.with_suffix(out_mp4.suffix + '.part')
    for n in range(1, attempts + 1):
        try:
            if tmp.exists():
                tmp.unlink()
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=300) as r:
                tmp.write_bytes(r.read())
            tmp.replace(out_mp4)
            if valid_mp4(out_mp4):
                return
            raise RuntimeError('downloaded file failed ffprobe validation')
        except Exception as e:
            print(f'download attempt {n}/{attempts} failed: {e}', flush=True)
            time.sleep(min(30, 3 * n))
    raise RuntimeError(f'failed to download valid mp4: {out_mp4}')
```

然后：
- 用 Telegram 原生附件直接发 `MEDIA:/tmp/output.mp4`
- 如果用户要链接，再上传到临时直链服务并验证 `HTTP 200`

## 给视频补声音的推荐流程

因为 3.0 Pro 本身无音轨，推荐：
1. 先生成无声视频
2. 用 TTS 生成中文旁白
3. 合成带声版 MP4

## 已验证输出特征（实测）

一次成功的 10 秒文生视频实测结果：
- 参数：`--frames 241 --aspect-ratio 16:9`
- 结果状态：`submit.code == 10000`，轮询最终 `status == done`
- 下载文件：MP4（`ISO Media, MP4 Base Media v1`）
- 实际时长：约 `10.04s`
- 实际帧数：`241`
- 实际平均帧率：`24fps`
- 实际分辨率：`1920x1088`
- 流信息：通常只有 `video` stream，没有 `audio` stream

说明：
- `16:9` 输出不一定是严格 `1920x1080`，实测可能为 `1920x1088`，属正常情况。
- 给用户交付前，最好实际检查时长、帧数、分辨率和是否带音轨，不要只凭接口参数推断。

### 用 PyAV 做验证
如果本机没有 ffprobe，可直接用 PyAV：

```python
import av
c = av.open('/path/to/output.mp4')
vs = next(s for s in c.streams if s.type == 'video')
print({
    'frames': vs.frames,
    'duration': float(vs.duration * vs.time_base) if vs.duration is not None else None,
    'avg_rate': float(vs.average_rate) if vs.average_rate is not None else None,
    'width': vs.width,
    'height': vs.height,
    'container_duration': float(c.duration / 1_000_000) if c.duration is not None else None,
    'streams': [s.type for s in c.streams],
})
```

### 新增实战结论：手机观看不要硬压横版，优先直接重生 9:16
如果用户明确说“手机里看比例不对 / 想要手机正常观看版”，不要先拿 16:9 结果去硬裁或强压成竖版；更稳的做法是直接用同一 prompt 重新提交一条：

```bash
set -a
source /root/.openclaw/secrets/volcengine.env
set +a
python3 /root/.hermes/skills/openclaw-shared/content-mint-scripts/scripts/jimeng_video_v30_pro.py \
  --prompt 'YOUR_PROMPT' \
  --frames 241 \
  --aspect-ratio 9:16 \
  --poll
```

已验证输出特征（10 秒 9:16 文生视频）：
- 实际分辨率：`1088x1920`
- 实际时长：约 `10.04s`
- 实际帧数：`241`
- 实际帧率：`24fps`
- 只有 `video` stream，无 `audio`

### 新增实战结论：Logo 水印后处理可直接用 ffmpeg
当用户要在 Jimeng 成片上加品牌 Logo（例如宣传片默认水印）时，可先把黑白 logo 处理成透明 PNG，再用 ffmpeg 叠加。实测稳定命令：

```bash
ffmpeg -y -i input.mp4 -i logo.png \
  -filter_complex "[1:v]scale=280:-1,format=rgba,colorchannelmixer=aa=0.30[wm];[0:v][wm]overlay=W-w-36:36" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a copy output.mp4
```

说明：
- 上述参数会把 logo 放在右上角，边距 `36px`
- `aa=0.30` 对应 30% 透明度
- 若原视频无音轨，`-c:a copy` 也不会报错，可安全复用
- 给 Telegram 交付前，最好再用 `ffprobe` 或 `PyAV` 验一次时长、分辨率、帧数

## 可直接复用的 prompt 模板

### 10 秒：日本公园春日散步
```text
A cute little girl strolling slowly through a peaceful Japanese park in spring, cherry blossoms in full bloom, warm sunlight, gentle breeze, flower petals drifting in the air, soft cinematic movement, natural walking, vivid spring colors, beautiful sakura trees, serene atmosphere, anime-inspired realism, highly detailed, 10-second cinematic shot
```

### 快速旁白方案
- 先确认视频时长
- 旁白尽量压到接近视频长度
- 太长的旁白会造成不匹配

### 已验证经验
- 原始 10 秒视频常见为只有 video stream，没有 audio stream
- 可用 `PyAV` 检查轨道
- 本机未必有 `ffmpeg/ffprobe`，不要默认存在；先检查
- 没有 ffmpeg 时，可用已安装的 `av`（PyAV）做简单音视频合成

## 常见坑

1. 不要再默认回到 Dreamina CLI 登录/导入 JSON 流程；该环境里用户已明确判定这套走不通。
2. 不要把 3.0 Pro 和数字人 OmniHuman 混为一谈：
   - `jimeng_ti2v_v30_pro`：文/图生视频，无原生音频
   - `jimeng_realman_avatar_picture_omni_v2`：图 + 音频驱动数字人
3. 不要在没读 `volcengine.env` 前就说“没凭据”。
4. 不要承诺 API 原生带声音；官方 3.0 Pro 文档不支持。
5. 长 prompt 建议控制在 400 字内，避免效果异常或不生效。
6. 新增实战结论：不要并发提交多个 Jimeng 3.0 Pro 视频任务。当前账号实测会命中并发限流，返回：
   - HTTP `429`
   - `code=50430`
   - `Request Has Reached API Concurrent Limit, Please Try Later`
7. 因此多段剧情片（如 Clip 1-8）应改成**严格串行**：
   - 一次只提交 1 个 clip
   - 等当前 clip 完成（拿到 `status == done` 和 `video_url`）后，再提交下一个
   - 不要因为想提速而同时跑 4/5/6/7/8；这样往往不是更快，而是直接触发限流
8. 若某次轮询日志长期停在 `in_queue`，不代表一定失败；要区分两种情况：
   - 还在排队，可继续等
   - 脚本轮询超时退出，日志尾部通常会带 `_timeout: true`
   这时应优先保留 `task_id`，必要时后续继续补轮询，而不是立刻认定该 clip 无结果
9. 实战建议：生成长篇剧情时，维护一个最小队列状态表：
   - `pending / in_progress / completed / failed / rate_limited / timed_out`
   先确保单段稳定落地，再继续下一段

## 多段剧情片推荐工作流（已验证）

适用于：短剧、分镜故事、8 段连续 clip 等。

### 1) 先写每段 prompt 到独立文件
例如：
- `replace_me_day_clip1a_prompt.txt`
- `replace_me_day_clip2a_prompt.txt`
- ...

### 2) 严格串行提交
单段命令模板：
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

### 3) 完成后再下载
从日志里取最终：
- `status == done`
- `video_url`

再执行：
```bash
curl -L --fail --silent --show-error 'VIDEO_URL' -o /path/to/output.mp4
```

### 4) 立刻验证文件
```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,r_frame_rate -of json /path/to/output.mp4
```

### 5) 再提交下一段
不要跳步。

## 如果后续要接配音
本次还验证了一条适合剧情短片的后处理链路：
- 即梦出无声视频
- Qwen TTS 生成中文旁白
- FFmpeg 合成带声版

如果用户要“即梦 → 千问TTS → FFmpeg合成”，优先建议：
1. 先把每段视频生成完并下载落地
2. 再根据每段真实时长写短版旁白文案
3. TTS 出音后按视频时长轻微加速/裁齐
4. 用 FFmpeg 合成最终带声版

这样比“一边生成视频一边并发配音”更稳，也更不容易在视频端撞限流。

### 新增实战结论：当前脚本默认只放行 5s / 10s，但后端实际支持到约 12s
这次实测新增了一个很关键的边界信息：

1. 本机脚本 `jimeng_video_v30_pro.py` 的 `--frames` 参数当前只允许：
- `121`（约 5 秒）
- `241`（约 10 秒）

2. 但这只是脚本层限制，不等于后端极限。

3. 直接绕过脚本、向真实 API 提交更大的 `frames` 时，后端返回了明确边界：
- `frames should be [73, 289]`

4. 实测：
- `361` 帧（原本想冲 15 秒）会被后端拒绝：
  - `Invalid Param: x2v pipeline: frames should be [73, 289]`
- `289` 帧可提交成功，并最终出片

5. `289` 帧的真实成片结果（9:16 实测）：
- 帧数：`289`
- 时长：约 `12.041667s`
- 帧率：`24fps`
- 分辨率：`1088x1920`
- 轨道：只有 `video`，无 `audio`

结论：
- 这条 Jimeng 3.0 Pro 链路目前不要再按 15 秒设计。
- 最稳妥的执行区间应理解为：
  - 标准档：`241` 帧 ≈ 10 秒
  - 加长档：`289` 帧 ≈ 12 秒
- 如果用户给的是 15 秒文字分镜，生成前应先压缩成 10~12 秒可执行版。

### 推荐执行策略
- 常规批量剧情片：默认继续用 `241` 帧（10 秒）
- 若某段信息量略大、10 秒装不下：可单独升级到 `289` 帧（约 12 秒）
- 不要把 15 秒整段原样提交给当前 Jimeng 3.0 Pro 链路

### 若需要复用 12 秒提交
当前脚本参数校验不支持 `289`，因此有两种做法：
1. 临时绕过脚本，直接调底层 API 提交 `frames=289`
2. 后续给脚本补丁，把 `--frames` 允许值从 `{121,241}` 扩展到包含 `289`

### 新增实战结论：10 秒剧情 clip 的 Qwen 旁白要先用“短文案试音”再决定怎么贴时长
在本机 9:16 Jimeng 10 秒成片里，视频时长通常约 `10.042s`。实测更稳的后处理策略是：

1. 先写一版短文案，直接让 Qwen 出原始语音。
2. 先测原始语音时长，再决定是：
   - 缩文案重生成
   - 轻微加速
   - 还是补尾静音
3. 不要一开始就用很长文案再强行大幅倍速，听感会明显变差。

#### 推荐目标区间
- 最理想：原始语音落在 `9.9s ~ 10.3s`
- 可接受：原始语音落在 `10.3s ~ 12.3s`，再用轻微 `atempo` 压到视频时长
- 若明显超过 `12.3s`，优先先缩短文案再重生，而不是硬压倍速

#### 本轮实测可复用经验
- `12.2465s -> 10.042s`，约 `1.2195x`：仍可接受
- `11.6865s -> 10.042s`，约 `1.1638x`：听感稳定
- `9.9265s -> 10.042s`：不要拉伸变速，优先 `apad + atrim` 轻补尾巴到视频时长

#### 推荐处理规则
- 若 `raw_audio > video_duration`：
  - 先算 `ratio = raw / video`
  - 若 `ratio <= 1.22`，可直接：
    - `ffmpeg -filter:a atempo=<ratio>`
  - 若 `ratio > 1.22`，优先缩文案重生成一版
- 若 `raw_audio < video_duration`：
  - 差距很小（例如 < 0.3s）时，优先：
    - `apad, atrim=0:<video_duration>`
  - 不要为了补几十到几百毫秒去做明显变速

#### 推荐工作流
1. `ffprobe` 先读视频时长
2. 生成 Qwen 原始语音
3. `ffprobe` 读原始语音时长
4. 根据时长差选：
   - 缩文案重生
   - `atempo`
   - `apad + atrim`
5. 再合成最终 MP4，并再次 `ffprobe` 校验总时长

#### 交付前必须核验
- 最终 MP4 同时有 `video` 和 `audio` stream
- `format.duration` 与原视频基本一致（例如仍为 `10.042s`）
- 没有尾部硬截断或明显语速失真

### 新增实战结论：整套 8 段都做完后，优先“统一后半段音频节奏”再总拼接，不要先乱改画面
当用户要把 `Clip 1-8` 拼成完整短片，而且前后几段是分批做的（例如 1-3 先做，4-8 后做），更稳的做法不是先去裁画面或拉伸画面，而是：

1. 先确认所有分段成片已经完全对齐：
   - 分辨率一致（例如 `1088x1920`）
   - 帧率一致（例如 `24fps`）
   - 每段都同时有 `video + audio`
   - 每段时长一致（例如都为 `10.042s`）
2. 再只对后半段（如 `4-8`）做**轻微音频统一**：
   - 小幅 `volume +/- 0.2 ~ 0.6 dB`
   - 极短 `afade in/out`
   - 不改画面长度
3. 最后再用 `concat` 一次性拼成完整长片

#### 为什么这样更稳
- 用户通常已经认可单段镜头节奏；乱改画面更容易把满意结果改坏。
- 后半段分批做出来的人声，最常见的不一致是：
  - 响度轻微差异
  - 段首/段尾切得过硬
- 这些问题优先在音频层做微调，风险最低。

#### 本轮实测可复用经验
在 `clip4-8` 已全部是 `10.042s` 的前提下，直接做以下处理很稳：
- `clip4: -0.2dB`
- `clip5: +0.3dB`
- `clip6: +0.6dB`
- `clip7: -0.4dB`
- `clip8: +0.6dB`
- 同时加：
  - `afade=t=in:st=0:d=0.06`
  - `afade=t=out:st=9.90:d=0.12`

处理后，`clip4-8` 的 `mean_volume` 可收敛到同一水平（本轮实测收敛到 `-26.5 dB`），总片衔接明显更顺。

#### 统一后半段音频的参考命令
```bash
ffmpeg -y -i input.mp4 \
  -filter_complex "[0:a]volume=+0.3dB,afade=t=in:st=0:d=0.06,afade=t=out:st=9.90:d=0.12[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k output_adj.mp4
```

#### 拼接 8 段总片的参考命令
当所有输入段的：
- 分辨率
- 帧率
- 音视频轨道结构
- 时长
都已经对齐后，可直接：

```bash
ffmpeg -y \
  -i clip1.mp4 -i clip2.mp4 -i clip3.mp4 -i clip4.mp4 \
  -i clip5.mp4 -i clip6.mp4 -i clip7.mp4 -i clip8.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a][3:v][3:a][4:v][4:a][5:v][5:a][6:v][6:a][7:v][7:a]concat=n=8:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k final.mp4
```

#### 总片交付前必须核验
- `ffprobe` 确认总片仍有 `video + audio`
- 总时长应约等于 `单段时长 × 段数`
  - 例如 `10.042 × 8 ≈ 80.334s`
- 后半段衔接处没有明显音量跳变
- 文件可直接在 Telegram 里原生播放

## 最短用户话术

```text
我会按之前的 Volc/Jimeng 3.0 Pro 脚本来跑：先用 /root/.openclaw/secrets/volcengine.env 的凭据提交生成，视频本身默认无声；如果你要声音，我再自动补中文旁白或配乐并合成带声版。
```
