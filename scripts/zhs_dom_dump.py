"""调试: 把智慧树登录页的 DOM 落盘, 方便找学校下拉的真实结构."""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = "https://ai-smart-course-student-pro.zhihuishu.com/"
PROFILE = Path(r"C:\code\campus-agent\.auth\zhihuishu")
OUT = Path(r"C:\code\campus-agent\data\raw")
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE), headless=False,
        viewport={"width": 1400, "height": 900}, locale="zh-CN",
        args=["--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        page.goto(ROOT, wait_until="commit", timeout=60_000)
    except Exception as exc:
        print("goto", type(exc).__name__)
    page.wait_for_timeout(9000)
    print("URL", page.url, flush=True)
    (OUT / "zhs_login_dom.html").write_text(page.content(), encoding="utf-8")
    print("frames", [f.url for f in page.frames], flush=True)
    page.wait_for_timeout(600_000)
    ctx.close()
