#!/usr/bin/env python3
"""
Bilibili web video publish helper.

Usage:
  DISPLAY=:99 python3 bilibili_publish_playwright.py \
    --video /abs/video.mp4 \
    --title '标题' \
    --desc '简介文案'

Notes:
- Requires an already logged-in persistent Chromium profile, or a visible noVNC window for QR login.
- Uses /root/.cache/bilibili-playwright-profile by default.
- Generates 4:3 and 16:9 covers from the video if --cover-* are not provided.
"""
import argparse, json, os, subprocess, time
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT_PROFILE = '/root/.cache/bilibili-playwright-profile'
UPLOAD_URL = 'https://member.bilibili.com/platform/upload/video/frame'
MANAGER_URL = 'https://member.bilibili.com/platform/upload-manager/article'


def sh(cmd):
    subprocess.run(cmd, shell=True, check=True)


def gen_covers(video: str, out_dir='/tmp/bili_cover'):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    c43 = out / 'cover_4_3.jpg'
    c169 = out / 'cover_16_9.jpg'
    if not c43.exists():
        sh(f"ffmpeg -y -ss 00:00:20 -i {json.dumps(video)} -frames:v 1 -vf 'scale=-1:1200,crop=1600:1200' {json.dumps(str(c43))}")
    if not c169.exists():
        sh(f"ffmpeg -y -ss 00:00:20 -i {json.dumps(video)} -frames:v 1 -vf 'scale=1600:900' {json.dumps(str(c169))}")
    return str(c43), str(c169)


def save(page, status, out_path, extra=None):
    body = page.locator('body').inner_text(timeout=8000)[:5000]
    shot = f'/tmp/bili_{status}_{int(time.time())}.png'
    try:
        page.screenshot(path=shot, full_page=False)
    except Exception:
        pass
    data = {'status': status, 'url': page.url, 'body': body, 'shot': shot, 'time': time.time()}
    if extra:
        data.update(extra)
    Path(out_path).write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(json.dumps(data, ensure_ascii=False), flush=True)
    return data


def fill_text(page, title, desc):
    title_ok = False
    for sel in ['input[placeholder*=标题]', 'textarea[placeholder*=标题]', 'input[type=text]', 'textarea']:
        try:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible(timeout=1000):
                loc.click(); page.keyboard.press('Control+A'); page.keyboard.type(title, delay=5)
                title_ok = True
                break
        except Exception:
            pass
    if not title_ok:
        page.mouse.click(550, 392); page.keyboard.press('Control+A'); page.keyboard.type(title, delay=5)
        title_ok = True

    desc_ok = False
    try:
        tas = page.locator('textarea')
        for i in range(tas.count() - 1, -1, -1):
            loc = tas.nth(i)
            if loc.is_visible(timeout=1000):
                loc.click(); page.keyboard.press('Control+A'); page.keyboard.type(desc, delay=5)
                desc_ok = True
                break
    except Exception:
        pass
    return title_ok, desc_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True)
    ap.add_argument('--title', required=True)
    ap.add_argument('--desc', default='')
    ap.add_argument('--profile', default=DEFAULT_PROFILE)
    ap.add_argument('--cover-4-3')
    ap.add_argument('--cover-16-9')
    ap.add_argument('--out', default='/tmp/bilibili_publish_result.json')
    args = ap.parse_args()

    video = os.path.abspath(args.video)
    assert os.path.exists(video), video
    c43, c169 = (args.cover_4_3, args.cover_16_9) if args.cover_4_3 and args.cover_16_9 else gen_covers(video)

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            args.profile,
            headless=False,
            viewport={'width': 1366, 'height': 860},
            args=['--no-sandbox', '--disable-dev-shm-usage', '--window-size=1366,860'],
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.set_default_timeout(30000)
        page.goto(UPLOAD_URL, wait_until='domcontentloaded')
        time.sleep(3)
        save(page, 'opened', args.out)

        # If QR login page is visible, stop and let operator scan in noVNC.
        body = page.locator('body').inner_text(timeout=8000)
        if '扫码登录' in body or '登录' in body and '发布视频' not in body:
            save(page, 'need_login_scan', args.out)
            ctx.close(); return

        if page.locator('text=继续编辑').count():
            page.locator('text=继续编辑').first.click(); time.sleep(4)
        elif page.locator('input[type=file]').count():
            page.locator('input[type=file]').first.set_input_files(video); time.sleep(8)

        # Wait for upload form.
        for _ in range(120):
            body = page.locator('body').inner_text(timeout=8000)
            if '上传完成' in body and '标题' in body:
                break
            time.sleep(2)
        save(page, 'form_ready', args.out)

        title_ok, desc_ok = fill_text(page, args.title, args.desc)
        save(page, 'text_filled', args.out, {'title_ok': title_ok, 'desc_ok': desc_ok})

        # Cover is mandatory in practice.
        page.evaluate('window.scrollTo(0,0)'); time.sleep(1)
        try:
            page.locator('text=封面设置').first.click(timeout=5000)
        except Exception:
            page.mouse.click(460, 550)
        time.sleep(3)
        for sel, cover in [
            ('.cover-editor-panel-canvas-empty.ratio_4_3 input[type=file]', c43),
            ('.cover-editor-panel-canvas-empty.ratio_16_9 input[type=file]', c169),
        ]:
            if page.locator(sel).count():
                page.locator(sel).first.set_input_files(cover); time.sleep(3)
        page.locator('text=完成').last.click(); time.sleep(5)
        save(page, 'cover_done', args.out)

        page.evaluate('window.scrollTo(0,document.body.scrollHeight)'); time.sleep(1)
        page.locator('text=立即投稿').last.click(); time.sleep(8)
        save(page, 'after_submit', args.out)

        for txt in ['确认', '确定', '我知道了', '暂不考虑', '立即投稿']:
            try:
                if page.locator(f'text={txt}').count():
                    page.locator(f'text={txt}').last.click(timeout=3000); time.sleep(3)
            except Exception:
                pass
        save(page, 'submitted', args.out)

        page.goto(MANAGER_URL, wait_until='domcontentloaded'); time.sleep(5)
        links = page.evaluate("""() => [...document.querySelectorAll('a')].map(a => ({text: (a.innerText || '').trim(), href: a.href}))""")
        bv = next((x['href'] for x in links if args.title[:10] in x.get('text','') and '/video/BV' in x.get('href','')), None)
        save(page, 'verified', args.out, {'bv_url': bv, 'links': links[:80]})
        ctx.close()

if __name__ == '__main__':
    main()
