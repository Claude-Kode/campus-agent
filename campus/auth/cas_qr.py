"""CAS 钉钉扫码登录.

这个 CAS 只保留了二维码入口:
    - 账号密码表单 id=fm1 在 HTML 里被整块注释掉了
    - 短信按钮 #getDynamic 的点击处理也被注释, 接口能发但短信到不了手机

页面自带的钉钉二维码还有布局 bug:
    #dingtalk_qrcode_container { width:150px; height:150px; overflow:hidden }
    #dingtalk_qrcode { width:300px; height:300px; transform:scale(.75); top:-37.5px }

225px 的二维码被塞进 150px 的裁切框, 只能看到中间一块. 这里把二维码整体搬到
全屏白底覆盖层, 按 340px 完整显示.

扫一次码拿到 TGC 之后, jwxt 会话由 TGC 静默续期. 注意 TGC 是绝对 24 小时,
不会因为换票而延长, 过期后需要重新扫码.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from campus import settings
from campus.config import AUTH_DIR

PROFILE = AUTH_DIR / "cas-profile"
CAS_STATE = AUTH_DIR / "swust-atrust" / "state.json"
JWXT_STATE = AUTH_DIR / "jwxt" / "session.json"

SERVICE = settings.url("jwxt_sso")
LOGIN_URL = f"{settings.url('cas')}?service={SERVICE}"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
)

PICK_DINGTALK = """() => {
  const tabs = [...document.querySelectorAll('button.scan-tab')];
  const dt = tabs.find(el => (el.innerText || '').trim() === '钉钉登录');
  if (dt) { dt.click(); return true; }
  return false;
}"""

OVERLAY = """() => {
  const box = document.getElementById('dingtalk_qrcode_container');
  const qr = document.getElementById('dingtalk_qrcode');
  if (!box || !qr) return 'no-box';
  if (document.getElementById('qr-overlay')) return 'exists';

  const ov = document.createElement('div');
  ov.id = 'qr-overlay';
  ov.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:2147483647;'
    + 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;'
    + 'font-family:system-ui,"Segoe UI","Microsoft YaHei";';

  const title = document.createElement('div');
  title.textContent = '用钉钉扫码登录';
  title.style.cssText = 'font-size:22px;font-weight:600;color:#1f2329;';

  const tip = document.createElement('div');
  tip.textContent = '扫完请在手机上点确认';
  tip.style.cssText = 'font-size:14px;color:#8a8f99;margin-bottom:8px;';

  const wrap = document.createElement('div');
  wrap.style.cssText = 'width:340px;height:340px;display:flex;align-items:center;justify-content:center;';

  box.style.cssText = 'width:340px !important;height:340px !important;overflow:visible !important;'
    + 'margin:0 !important;position:static !important;';
  qr.style.cssText = 'position:static !important;width:340px !important;height:340px !important;'
    + 'margin:0 !important;transform:none !important;';

  const frame = document.querySelector('iframe[src*="dingtalk"]');
  if (frame) {
    frame.style.cssText = 'width:340px !important;height:340px !important;border:0 !important;display:block !important;';
  }

  wrap.appendChild(box);
  ov.appendChild(title);
  ov.appendChild(tip);
  ov.appendChild(wrap);
  document.body.appendChild(ov);
  return 'ok';
}"""


def save_cookies(cookies: list[dict]) -> bool:
    cas = [c for c in cookies if "cas.swust.edu.cn" in (c.get("domain") or "")]
    if not any(c["name"] == "TGC" for c in cas):
        print("没有 TGC, 登录未完成, 不覆盖旧会话")
        return False

    old: dict = {}
    if CAS_STATE.exists():
        try:
            old = json.loads(CAS_STATE.read_text(encoding="utf-8"))
        except Exception:
            old = {}
    keep = [c for c in old.get("cookies", []) if "cas.swust.edu.cn" not in (c.get("domain") or "")]
    old["cookies"] = keep + cas
    old.setdefault("origins", [])
    CAS_STATE.parent.mkdir(parents=True, exist_ok=True)
    CAS_STATE.write_text(json.dumps(old, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"CAS cookie 已保存: {CAS_STATE}")

    jwxt = [c for c in cookies
            if "jwxt.swust.edu.cn" in (c.get("domain") or "") and c.get("value")]
    if jwxt:
        jar = [{"name": c["name"], "value": c["value"],
                "domain": c.get("domain", ""), "path": c.get("path", "/")} for c in jwxt]
        JWXT_STATE.parent.mkdir(parents=True, exist_ok=True)
        JWXT_STATE.write_text(json.dumps(jar, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"jwxt cookie {len(jar)} 个 -> {JWXT_STATE}")
    else:
        print("WARN 有 TGC 但没有 jwxt cookie")

    for cookie in cas:
        if cookie["name"] == "TGC" and (cookie.get("expires") or 0) > 0:
            print("TGC 有效期至: " + time.strftime("%m-%d %H:%M", time.localtime(cookie["expires"])))
            break
    return True


def login_via_qr(timeout: int = 900) -> bool:
    """弹出扫码窗口, 等用户用钉钉扫码. 返回是否拿到 TGC."""
    PROFILE.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE),
            headless=False,
            viewport={"width": 1100, "height": 800},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            user_agent=UA,
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"],
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(3000)
        page.bring_to_front()
        page.evaluate(PICK_DINGTALK)
        page.wait_for_timeout(2500)
        page.evaluate(OVERLAY)
        page.bring_to_front()
        print("二维码已全屏显示, 请扫码", flush=True)

        deadline = time.time() + timeout
        done = False
        last_note = 0.0
        while time.time() < deadline:
            page.wait_for_timeout(1000)
            for candidate in list(ctx.pages):
                if candidate.url.startswith(settings.url("jwxt")):
                    print("已跳转 jwxt", flush=True)
                    page = candidate
                    done = True
                    deadline = 0
                    break
            if deadline == 0:
                break
            try:
                # 二维码过期会自动刷新, 覆盖层被重载掉就补回来
                if not page.evaluate("() => !!document.getElementById('qr-overlay')"):
                    page.evaluate(PICK_DINGTALK)
                    page.evaluate(OVERLAY)
            except Exception:
                pass
            now = time.time()
            if now - last_note > 120:
                last_note = now
                print(f"等待扫码, 还剩 {int(deadline - now)}s", flush=True)

        cookies = ctx.cookies()
        ok = save_cookies(cookies)
        page.wait_for_timeout(1500)
        ctx.close()

    return ok
