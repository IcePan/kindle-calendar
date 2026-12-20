#!/usr/bin/env python3
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import time

ROOT = Path(__file__).resolve().parent
HTML_FILE = ROOT / "src" / "index.html"
OUTPUT_DIR = ROOT / "output"
PREVIEW_FILE = OUTPUT_DIR / "dashboard-landscape.png"
KINDLE_FILE = OUTPUT_DIR / "dash-landscape-kindle.png"

WIDTH = 1024
HEIGHT = 758

def main():
    if not HTML_FILE.exists():
        raise FileNotFoundError("找不到 src/index.html，请确认脚本放在 kindle-calendar 项目根目录。")

    OUTPUT_DIR.mkdir(exist_ok=True)
    page_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=1,
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        page.goto(HTML_FILE.as_uri(), wait_until="load", timeout=60000)

        # 等待农历、天气和每日一言等异步内容加载；网络异常时也允许生成预览。
        try:
            page.wait_for_function(
                """() => {
                    const t = document.getElementById('temperature');
                    const q = document.getElementById('dailyQuote');
                    return (t && t.textContent && t.textContent !== '获取中...') &&
                           (q && q.textContent && q.textContent.length > 0);
                }""",
                timeout=25000,
            )
        except Exception:
            pass

        page.wait_for_timeout(1500)

        # 记录页面实际高度，预览图先按屏幕尺寸截取，便于检查是否有内容溢出。
        page.screenshot(path=str(PREVIEW_FILE), full_page=False)
        browser.close()

    # Kindle PW2 横屏专用图：将 1024×758 横版画面旋转为 758×1024 帧缓冲方向。
    with Image.open(PREVIEW_FILE) as image:
        if image.size != (WIDTH, HEIGHT):
            image = image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        rotated = image.rotate(90, expand=True)
        rotated = rotated.convert("L")
        rotated.save(KINDLE_FILE, format="PNG", optimize=True)

    print("生成完成：")
    print(f"预览图：{PREVIEW_FILE}")
    print(f"Kindle 图：{KINDLE_FILE}")
    print(f"预览图尺寸：{WIDTH} × {HEIGHT}")
    print(f"Kindle 图尺寸：{HEIGHT} × {WIDTH}")

    if page_errors:
        print("页面 JavaScript 错误（供排查）：")
        for error in page_errors:
            print("-", error)

if __name__ == "__main__":
    main()
