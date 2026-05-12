# FFmpeg 常用命令速查模板

适用项目：AI 短片 / Jimeng + Qwen 旁白 / 多段 clip 拼接

## 一、先查媒体信息

### 1. 查视频/音频基础信息
```bash
ffprobe -v error -show_entries format=duration,size:stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels -of json input.mp4
```

用途：
- 看时长
- 看分辨率
- 看帧率
- 看是否有音轨
- 看音频采样率/声道

### 2. 只看总时长
```bash
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 input.mp4
```

## 二、视频与音频合成

### 1. 把视频和旁白音频合成单段成片
```bash
ffmpeg -y -i clip.mp4 -i tts.wav \
  -map 0:v -map 1:a \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  clip_with_qwen.mp4
```

适用：
- 原始音频时长已经基本匹配视频

### 2. 音频稍长，先加速再合成
```bash
ffmpeg -y -i clip.mp4 -i tts.wav \
  -filter_complex "[1:a]atempo=1.16,atrim=0:10.042[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  clip_with_qwen.mp4
```

说明：
- `atempo` 填 raw_audio_duration / video_duration
- `atrim` 终点填视频时长

### 3. 音频略短，补尾静音再合成
```bash
ffmpeg -y -i clip.mp4 -i tts.wav \
  -filter_complex "[1:a]apad,atrim=0:10.042[a]" \
  -map 0:v -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  clip_with_qwen.mp4
```

适用：
- 音频只比视频短一点点
- 不想硬拉伸语速

## 三、只处理音频

### 1. 轻微调音量
```bash
ffmpeg -y -i input.mp4 -filter:a "volume=+0.3dB" -c:v copy -c:a aac -b:a 192k output.mp4
```

### 2. 增加淡入淡出
```bash
ffmpeg -y -i input.mp4 \
  -filter:a "afade=t=in:st=0:d=0.06,afade=t=out:st=9.90:d=0.12" \
  -c:v copy -c:a aac -b:a 192k output.mp4
```

### 3. 同时调音量 + 淡入淡出
```bash
ffmpeg -y -i input.mp4 \
  -filter_complex "[0:a]volume=+0.3dB,afade=t=in:st=0:d=0.06,afade=t=out:st=9.90:d=0.12[a]" \
  -map 0:v -map "[a]" \
  -c:v copy -c:a aac -b:a 192k output.mp4
```

### 4. 单独导出音频
```bash
ffmpeg -y -i input.mp4 -vn -c:a pcm_s16le output.wav
```

### 5. 把 wav 转 aac
```bash
ffmpeg -y -i input.wav -c:a aac -b:a 192k output.m4a
```

## 四、拼接多个 clip

### 1. 滤镜 concat 方式（最稳）
```bash
ffmpeg -y \
  -i clip1.mp4 -i clip2.mp4 -i clip3.mp4 -i clip4.mp4 \
  -i clip5.mp4 -i clip6.mp4 -i clip7.mp4 -i clip8.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a][3:v][3:a][4:v][4:a][5:v][5:a][6:v][6:a][7:v][7:a]concat=n=8:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  final.mp4
```

适用：
- 输入片段参数已基本统一
- 想稳妥输出一份标准化总片

### 2. concat demuxer 方式（参数完全一致时更快）
先写文件：
```text
file 'clip1.mp4'
file 'clip2.mp4'
file 'clip3.mp4'
```

再执行：
```bash
ffmpeg -y -f concat -safe 0 -i concat_list.txt -c copy final.mp4
```

注意：
- 只有所有输入编码参数完全一致时才建议 `-c copy`
- 否则容易出问题

## 五、加字幕/片头/片尾

### 1. 简单烧录单行文字
```bash
ffmpeg -y -i input.mp4 \
  -vf "drawtext=text='替我活一天':fontcolor=white:fontsize=72:borderw=3:bordercolor=black:x=(w-text_w)/2:y=180" \
  -c:a copy output.mp4
```

### 2. 片头字幕只在前 2.7 秒显示
```bash
ffmpeg -y -i input.mp4 \
  -vf "drawtext=text='替我活一天':fontcolor=white:fontsize=72:borderw=3:bordercolor=black:x=(w-text_w)/2:y=180:enable='between(t,0,2.7)'" \
  -c:a copy output.mp4
```

### 3. 片尾字幕只在最后约 3 秒显示
假设总时长约 80.334 秒：
```bash
ffmpeg -y -i input.mp4 \
  -vf "drawtext=text='完':fontcolor=white:fontsize=72:borderw=3:bordercolor=black:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,77.3,80.334)'" \
  -c:a copy output.mp4
```

## 六、加 Logo / 水印

### 1. 右上角叠加透明 logo
```bash
ffmpeg -y -i input.mp4 -i logo.png \
  -filter_complex "[1:v]scale=280:-1,format=rgba,colorchannelmixer=aa=0.30[wm];[0:v][wm]overlay=W-w-36:36" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a copy output.mp4
```

说明：
- `aa=0.30` 为 30% 透明度
- `W-w-36:36` 表示右上角，边距 36px

## 七、裁剪 / 缩放 / 统一比例

### 1. 统一输出为 1088x1920
```bash
ffmpeg -y -i input.mp4 -vf "scale=1088:1920" -c:a copy output.mp4
```

### 2. 横版转竖版中间裁切（谨慎）
```bash
ffmpeg -y -i input.mp4 -vf "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1088:1920" -c:a copy output.mp4
```

注意：
- 能重新生成 9:16 时，优先重生，不建议硬裁横版

## 八、抽帧 / 取封面

### 1. 截取某一秒画面做封面
```bash
ffmpeg -y -ss 3 -i input.mp4 -frames:v 1 cover.jpg
```

### 2. 截取中间帧做封面
```bash
ffmpeg -y -ss 5 -i input.mp4 -frames:v 1 cover.jpg
```

## 九、常见验证命令

### 1. 验证是否同时有音视频轨
```bash
ffprobe -v error -show_entries stream=codec_type -of default=nw=1 input.mp4
```

### 2. 验证最终时长
```bash
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 final.mp4
```

### 3. 验证分辨率和帧率
```bash
ffprobe -v error -show_entries stream=width,height,r_frame_rate -of json final.mp4
```

## 十、推荐默认编码参数

大多数短片导出可先用这套：
```bash
-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k
```

说明：
- `crf 18`：画质较稳
- `yuv420p`：兼容大多数平台
- `aac 192k`：语音内容足够用

## 十一、实战注意事项

1. 总拼接前先确保每段参数一致
2. 能只动音频时，就别动画面
3. 片头/片尾字幕建议最后再加
4. 如果只是补尾，不要乱变速
5. 如果音频明显太长，优先改文案，不要硬压太多 atempo
6. 发布前一定再跑一次 ffprobe，别靠肉眼猜

## 十二、最常用的 5 条命令

### 单段合成
```bash
ffmpeg -y -i clip.mp4 -i tts.wav -filter_complex "[1:a]apad,atrim=0:10.042[a]" -map 0:v -map "[a]" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k clip_with_qwen.mp4
```

### 后半段轻微调音
```bash
ffmpeg -y -i input.mp4 -filter_complex "[0:a]volume=+0.3dB,afade=t=in:st=0:d=0.06,afade=t=out:st=9.90:d=0.12[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k output.mp4
```

### 8 段拼接
```bash
ffmpeg -y -i clip1.mp4 -i clip2.mp4 -i clip3.mp4 -i clip4.mp4 -i clip5.mp4 -i clip6.mp4 -i clip7.mp4 -i clip8.mp4 -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a][3:v][3:a][4:v][4:a][5:v][5:a][6:v][6:a][7:v][7:a]concat=n=8:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k final.mp4
```

### 加标题
```bash
ffmpeg -y -i final.mp4 -vf "drawtext=text='替我活一天':fontcolor=white:fontsize=72:borderw=3:bordercolor=black:x=(w-text_w)/2:y=180:enable='between(t,0,2.7)'" -c:a copy final_titled.mp4
```

### 查最终文件
```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate -of json final_titled.mp4
```