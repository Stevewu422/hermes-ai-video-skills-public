<!-- Archived from skill: tiktok-studio-web-upload; absorbed into umbrella: one-click-seven-platform-video-publish. -->

---
name: tiktok-studio-web-upload
description: 在 Linux 服务器上通过 TikTok Studio 网页端完成个人账号视频上传与发布：远程桌面扫码登录、必要时将 .MOV 无损改封装为 .mp4、进入编辑页并完成发布。
tags: [tiktok, tiktok-studio, upload, web, qr-login, remote-desktop, playwright]
version: 1.0
---

# TikTok Studio 网页直传（个人账号）

## 何时使用
适用于：
- 主人要用个人 TikTok 账号直接从网页端上传视频
- 官方 API OAuth / redirect_uri / token_url 还没准备好
- 允许用 TikTok App 扫码登录网页端
- 需要在服务器上操作、但主人可以配合扫码

不适用于：
- 纯 API 全自动发帖
- 没法扫码登录 TikTok 的场景

## 核心结论
1. TikTok Studio 网页直传可行。
2. 个人号可以走网页上传，不必先卡在官方 API。
3. 某些 .MOV 文件在 TikTok Studio 网页端会触发通用报错 “Something went wrong”，即使编码本身是 H.264/AAC。
4. 这种情况下，先无损改封装成 .mp4 再传，成功率显著更高。
5. 发布前要先给主人看编辑页；最终点击 Post 属于对外发布动作，要有主人明确授权。

## 预备条件
- 服务器已安装：
  - Chromium / Playwright 浏览器
  - Xvfb
  - x11vnc
  - noVNC / websockify
  - cloudflared
  - ffmpeg / ffprobe
- 可用 DISPLAY，例如 :99
- 主人可以使用 TikTok App 扫码登录

## 标准流程

### 1. 启动远程桌面
起虚拟桌面、VNC、noVNC：

```bash
Xvfb :99 -screen 0 1440x900x24
x11vnc -display :99 -forever -shared -nopw -rfbport 5901
websockify --web /usr/share/novnc/ 6080 localhost:5901
```

### 2. 暴露临时公网入口
优先用 cloudflared：

```bash
cloudflared tunnel --url http://127.0.0.1:6080 --no-autoupdate
```

拿到 trycloudflare 链接后，给用户使用：

```text
https://<random>.trycloudflare.com/vnc.html?autoconnect=1&resize=scale
```

### 3. 打开 TikTok Studio 上传页
在虚拟桌面里启动浏览器，使用持久化 profile：

```bash
DISPLAY=:99 /root/.cache/ms-playwright/chromium-1208/chrome-linux64/chrome \
  --no-sandbox \
  --disable-dev-shm-usage \
  --user-data-dir=/tmp/tiktok-manual-profile \
  --no-first-run \
  --no-default-browser-check \
  --disable-sync \
  --new-window 'https://www.tiktok.com/tiktokstudio/upload?from=webapp'
```

说明：
- `--user-data-dir=/tmp/tiktok-manual-profile` 用于保留登录态
- 后续自动化也要复用同一个 profile

### 4. 主人扫码登录
让主人进入远程桌面页面后：
- 点 `Use QR code`
- 用 TikTok App 扫码
- 等待进入 TikTok Studio 上传页

验证登录成功的信号：
- 页面不再显示 `Log in to TikTok`
- 可见 `Select video to upload`
- 页面存在 `input[type="file"]`

### 5. 先检查视频格式
先看原视频信息：

```bash
file -b /path/to/video
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,codec_type,width,height,avg_frame_rate \
  -of json /path/to/video
```

如果视频是 `.MOV`，即使内部是 H.264 + AAC，也要提高警惕。

### 6. 如果 .MOV 网页直传报通用错，先无损改封装为 .mp4
症状：
- 上传后页面只显示：
  - `Something went wrong`
  - `Please try again`
- 页面不给具体错误码

推荐处理：

```bash
ffmpeg -y -i /path/to/input.MOV -c copy /tmp/tiktok_upload_retry.mp4
```

这是无损改封装，不重编码，速度快、风险低。

### 7. 自动把视频送进 TikTok Studio 编辑页
核心思路：
- 复用 `/tmp/tiktok-manual-profile`
- 打开上传页
- 对 `input[type="file"]` 调用 `set_input_files()`
- 等待编辑页元素出现

编辑页就绪信号通常包括：
- `Uploaded`
- `Description`
- `Replace`
- 右侧手机预览

### 8. 清理挡路弹窗
常见弹窗：
- `Turn on automatic content checks?`
  - 可点 `Cancel`
- `New editing features added`
  - 可点 `Got it`

如果不清掉，可能：
- 描述字段改不进去
- Post 按钮被挡住

### 9. 填写文案
进入编辑页后，找到：
- `textarea`
- 或 `[contenteditable="true"]`

清空并输入最终文案，例如：

```text
日本的樱花开了
```

说明：
- 如果脚本日志显示 `TITLE_SET=False`，不要立刻下结论。
- 要再次抓图验证真实页面内容；本次实战里，页面实际已成功显示新文案，但自动日志曾误报未写入。

### 10. 发布前给主人确认
这是强制步骤。
发布前给主人确认：
- 视频已上传
- 文案是否正确
- 页面是否在可发状态
- 是否明确授权点击 `Post`

对外发布动作必须拿到类似：

```text
可以发
```

### 11. 点击 Post
确认授权后：
- 滚动页面到底部或按钮可见区域
- 点击 `Post`
- 等待页面跳转或成功提示

如果截图里暂时看不到 `Post`：
- 不代表没有
- 很可能在页面更下方，需要继续滚动

## 常见坑点

### 坑 1：.MOV 直传失败但文件本身没问题
现象：
- H.264 + AAC 正常
- 分辨率、时长、大小也都正常
- 但网页端报 `Something went wrong`

处理：
- 先 `ffmpeg -c copy` 改成 `.mp4`
- 再重试上传

### 坑 2：登录没丢，但自动化进不去
现象：
- 第二个 Playwright 实例报 profile lock / SingletonLock

处理：
- 先关掉旧的 `tiktok-manual-profile` 浏览器进程
- 再用同一 profile 重启自动会话

### 坑 3：弹窗挡住描述或 Post
现象：
- 视频已上传，但文案改不进去
- 看不到 Post
- 页面被教学弹窗或自动检查弹窗盖住

处理：
- 依次尝试点：`Cancel`、`Got it`、`Skip`、`Close`
- 处理后再改文案

### 坑 4：日志误报与页面真实状态不一致
现象：
- 自动脚本输出 `TITLE_SET=False`
- 但截图里实际文案已经改成功

处理：
- 以截图 / 页面可视状态为准
- 不要只看自动日志

## 验证

### 登录成功验证
满足任意多数即可：
- 不再显示 `Log in to TikTok`
- 可见 `Select video to upload`
- 存在 `input[type="file"]`

### 上传成功验证
页面出现：
- 文件名
- `Uploaded (...MB)`
- `Replace`
- `Description`
- 右侧视频预览

### 文案改成功验证
- 页面 Description 区显示目标文案
- 右侧预览同步显示目标文案

### 可发布验证
- 无错误提示
- 无挡路弹窗
- 页面存在或可滚动找到 `Post`

## 推荐自动化骨架
优先复用：
- 持久化 profile：`/tmp/tiktok-manual-profile`
- 远程桌面 DISPLAY：`:99`
- 输入文件选择器：`input[type="file"]`
- 出错时总要截图复核，不要只信日志

## 本次实战已验证的有效做法
- TikTok Studio 上传页：
  `https://www.tiktok.com/tiktokstudio/upload?from=webapp`
- 原缓存视频：
  `/root/.hermes/cache/video/video_4bea8c51f5a9_IMG_3260.MOV`
- 无损改封装后可用文件：
  `/tmp/tiktok_upload_retry.mp4`
- 远程登录 profile：
  `/tmp/tiktok-manual-profile`

## 成功标准
1. 主人扫码登录成功
2. `.mp4` 文件进入 TikTok Studio 编辑页
3. 文案改成目标内容
4. 主人明确授权后点击 `Post`
5. 页面进入已发出或后续成功状态

---
参考：TikTok Studio 网页端实战排障 + 主人授权后的最终发布流程
