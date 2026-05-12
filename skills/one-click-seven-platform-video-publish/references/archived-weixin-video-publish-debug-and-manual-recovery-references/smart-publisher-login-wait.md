# 智能发布器登录等待经验：不要刷新二维码页

## 触发背景
在实现微信视频号方案 B（Playwright 智能浏览器发布器）时，旧逻辑在 `check-login` 等待扫码阶段每 5 秒执行一次 `page.goto(CREATE_URL)`。由于未登录会重定向到 `channels.weixin.qq.com/login.html`，这等价于反复刷新二维码页。

用户反馈：网页登录页“总刷新”。

## 错误模式
```python
while time.time() < deadline:
    await page.wait_for_timeout(5000)
    if 'login' in page.url:
        await page.goto(CREATE_URL)  # 错：刷新/重建登录二维码
```

后果：
- 二维码不断刷新或失效；
- 用户扫码过程中被打断；
- 手机确认后仍可能无法进入后台；
- 体验很差，容易误判为微信本身不稳定。

## 正确模式
等待登录期间不刷新页面，只轮询当前 URL/DOM：

```python
while time.time() < deadline:
    await page.wait_for_timeout(5000)
    state = await classify_state(page)
    if state in ('create_page', 'platform_logged_in') or ('login' not in page.url and 'platform' in page.url):
        await page.goto(CREATE_URL)
        await context.storage_state(path=cookie_path)
        break
```

## 操作规程
1. 若 cookie 失效，启动可视浏览器并进入登录页。
2. 开 noVNC/cloudflared 给用户扫码。
3. 等待扫码期间：
   - 不 `page.reload()`；
   - 不重复 `page.goto(CREATE_URL)`；
   - 不重启浏览器；
   - 只读 URL、title、body、关键元素。
4. 检测到登录成功后，再跳转发布页并保存 `storage_state`。
5. 如果用户说“页面总刷新”，立即杀旧等待进程并修为“不刷新等待”，再给稳定二维码。

## 本机会用脚本
本次落地脚本：
`/root/.hermes/scripts/weixin_video_smart_publisher.py`

脚本要点：
- 默认 `--click-publish` 未给时不真正发布；
- `--wait-login-timeout` 等待扫码并保存登录态；
- 登录等待逻辑必须保持“不刷新二维码页”。
