# Clip 命名与文件清单模板

项目名：
项目代号：
输出目录：
总段数：
默认比例：9:16
默认单段时长：10 秒

## 一、命名规则

建议统一格式：
- 原始 prompt：
  项目名_clip01_prompt.txt
- Jimeng 原始视频：
  项目名_clip01_raw.mp4
- Qwen 原始语音：
  项目名_clip01_qwen_raw.wav
- 调整后语音：
  项目名_clip01_qwen_fit.wav
- 单段带声成片：
  项目名_clip01_with_qwen.mp4
- 单段调音版：
  项目名_clip01_with_qwen_adj.mp4
- 全片拼接版：
  项目名_full_1toN.mp4
- 全片字幕发布版：
  项目名_full_1toN_titled.mp4
- 发布结果：
  项目名_publish_results.md

注意：
- Clip 编号统一补零，例如 `clip01`、`clip02`
- 不要混用 `clip1` 和 `clip01`
- raw / fit / with_qwen / adj 语义固定，不要随意改名

## 二、目录建议

```text
项目输出目录/
├── storyboard/
│   ├── 项目名_storyboard.md
│   ├── 项目名_clip01_prompt.txt
│   ├── 项目名_clip02_prompt.txt
│   └── ...
├── raw_video/
│   ├── 项目名_clip01_raw.mp4
│   ├── 项目名_clip02_raw.mp4
│   └── ...
├── raw_audio/
│   ├── 项目名_clip01_qwen_raw.wav
│   ├── 项目名_clip02_qwen_raw.wav
│   └── ...
├── fit_audio/
│   ├── 项目名_clip01_qwen_fit.wav
│   ├── 项目名_clip02_qwen_fit.wav
│   └── ...
├── clip_exports/
│   ├── 项目名_clip01_with_qwen.mp4
│   ├── 项目名_clip02_with_qwen.mp4
│   ├── 项目名_clip01_with_qwen_adj.mp4
│   └── ...
├── final/
│   ├── 项目名_full_1toN.mp4
│   ├── 项目名_full_1toN_titled.mp4
│   └── concat_list.txt
└── publish/
    ├── 项目名_publish_results.md
    ├── 项目名_publish_payload.json
    └── links.txt
```

## 三、逐段文件清单

### Clip 01
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 02
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 03
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 04
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 05
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 06
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 07
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

### Clip 08
- prompt 文件：
- raw 视频：
- raw 音频：
- fit 音频：
- 单段成片：
- 是否已验收：是 / 否
- 备注：

## 四、总片文件清单

- concat_list.txt：
- 全片拼接版：
- 全片字幕发布版：
- 封面：
- 发布结果汇总：

## 五、状态标记建议

每段建议维护以下状态：
- prompt_done
- video_done
- audio_done
- audio_fitted
- clip_export_done
- checked
- final_included
- published

## 六、快速核对清单

- [ ] 所有 clip 编号格式一致
- [ ] 所有 prompt 文件已落地
- [ ] 所有 raw 视频已下载
- [ ] 所有 raw 音频已生成
- [ ] 所有 fit 音频已处理
- [ ] 所有单段成片已导出
- [ ] 总片文件已导出
- [ ] 发布版文件已导出
