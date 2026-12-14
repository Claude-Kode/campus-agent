"""智慧树登录态维护.

智慧树登录用学号 + 密码, 提交后可能弹滑块验证. 滑块属于人机校验,
脚本不代拖, 只负责把表单填好并等人完成, 然后导出 storage_state 给采集器复用.
"""

from __future__ import annotations

import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from campus import credentials, settings
from campus.config import AUTH_DIR, DATA_DIR

ROOT = settings.url("zhihuishu")
PROFILE = AUTH_DIR / "zhihuishu"
STATE = PROFILE / "state.json"
SHOTS = DATA_DIR / "raw" / "zhs_login"

_CREDS = credentials.get("zhihuishu")
STUDENT_ID = _CREDS["student_id"]
PASSWORD = _CREDS["password"]
SCHOOL = "西南科技大学"

LOGIN_FORM = ".el-form-item.school"


def shot(page, name: str) -> None:
    try:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / f"{name}.png"))
        print("shot", name, flush=True)
    except Exception:
        pass


def step(name: str):
    """装饰器: 单步失败不影响后续步骤, 并打印原因."""

    def wrapper(fn):
        def run(page):
            try:
                fn(page)
                print("ok", name, flush=True)
                return True
            except Exception as exc:
                print(f"fail {name}: {type(exc).__name__}: {str(exc)[:100]}", flush=True)
                return False

        return run

    return wrapper


@step("tab")
def _tab(page) -> None:
    page.get_by_role("tab", name="学号登录").click(timeout=5000)


@step("school")
def _school(page) -> None:
    page.locator(f"{LOGIN_FORM} .el-select__wrapper").first.click(timeout=6000)
    page.wait_for_timeout(700)
    page.locator(f"{LOGIN_FORM} input.el-select__input").first.fill(SCHOOL)
    page.wait_for_timeout(1500)
    page.get_by_role("option", name=SCHOOL, exact=False).first.click(timeout=6000)
    page.wait_for_timeout(400)


@step("account")
def _account(page) -> None:
    page.get_by_placeholder("请输入您的学号").fill(STUDENT_ID)
    page.get_by_placeholder("请输入密码").fill(PASSWORD)


@step("agree")
def _agree(page) -> None:
    page.locator(".el-checkbox").first.click(timeout=4000)


@step("submit")
def _submit(page) -> None:
    box = page.evaluate(
        """() => {
          const els = [...document.querySelectorAll('button, div, span, a')].filter(el => {
            const t = (el.innerText || '').trim();
            if (t !== '登录') return false;
            if (el.children.length > 1) return false;
            const r = el.getBoundingClientRect();
            return r.width > 40 && r.height > 20;
          });
          if (!els.length) return null;
          const el = els[els.length - 1];
          const r = el.getBoundingClientRect();
          return {x: r.x + r.width / 2, y: r.y + r.height / 2, tag: el.tagName};
        }"""
    )
    if not box:
        raise RuntimeError("找不到登录按钮")
    page.mouse.click(box["x"], box["y"])


def ensure_login(timeout: int = 900) -> bool:
    """打开窗口登录. 表单由脚本填, 滑块由用户拖. 成功返回 True."""
    PROFILE.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE),
            headless=False,
            viewport={"width": 1400, "height": 900},
            locale="zh-CN",
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"],
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(ROOT, wait_until="commit", timeout=90_000)
        except Exception:
            pass
        page.wait_for_timeout(9000)
        page.bring_to_front()
        shot(page, "31_open")

        if page.locator(LOGIN_FORM).count() == 0:
            print("已经是登录状态", flush=True)
            ctx.storage_state(path=str(STATE))
            ctx.close()
            return True

        print("需要登录: 自动填学号密码, 滑块请手动拖一下", flush=True)
        _tab(page)
        _school(page)
        _account(page)
        _agree(page)
        page.wait_for_timeout(500)
        shot(page, "32_filled")
        _submit(page)
        page.wait_for_timeout(4000)
        shot(page, "33_after_submit")

        deadline = time.time() + timeout
        ok = False
        while time.time() < deadline:
            page.wait_for_timeout(1500)
            try:
                if page.locator(LOGIN_FORM).count() == 0:
                    page.wait_for_timeout(3000)
                    if page.locator(LOGIN_FORM).count() == 0:
                        ok = True
                        break
            except Exception:
                pass

        if ok:
            ctx.storage_state(path=str(STATE))
            print(f"登录成功, 登录态已保存: {STATE}", flush=True)
        else:
            shot(page, "34_timeout")
            print("等待超时, 登录未完成", flush=True)

        page.wait_for_timeout(1000)
        ctx.close()
        return ok
