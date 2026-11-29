#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import json
import hashlib
import subprocess
import requests
from seleniumbase import SB

# ─────────────────────────── 多账号配置 ───────────────────────────
# 支持两种方式：
#   方式1（推荐多账号）：ACCOUNTS 环境变量，JSON 数组格式
#     [{"email":"a@x.com","password":"pw1"},{"email":"b@x.com","password":"pw2"}]
#   方式2（单账号兼容）：KATABUMP_EMAIL + KATABUMP_PASSWORD 环境变量
def _load_accounts():
    raw = os.environ.get("ACCOUNTS", "").strip()
    if raw:
        try:
            accs = json.loads(raw)
            if isinstance(accs, list) and accs:
                return accs
        except json.JSONDecodeError:
            print("⚠️ ACCOUNTS 格式错误，回退到单账号模式")
    email    = os.environ.get("KATABUMP_EMAIL", "").strip()
    password = os.environ.get("KATABUMP_PASSWORD", "").strip()
    if email and password:
        return [{"email": email, "password": password}]
    return []

ACCOUNTS = _load_accounts()

# ─────────────────────── 通知渠道配置 ───────────────────────────────
TG_CHAT_ID    = os.environ.get("TG_CHAT_ID", "").strip()
TG_BOT_TOKEN  = os.environ.get("TG_BOT_TOKEN", "").strip()
WXPUSH_SPT    = os.environ.get("WXPUSH_SPT", "").strip()          # Server酱 SendKey
BARK_URL      = os.environ.get("BARK_URL", "").strip()             # Bark推送 URL，如 https://api.day.app/<key>
DINGTALK_TOKEN= os.environ.get("DINGTALK_TOKEN", "").strip()       # 钉钉机器人 access_token

BASE_URL = "https://dashboard.katabump.com"


# ══════════════════════════════════════════════════════════════════
#  工具函数
# ══════════════════════════════════════════════════════════════════

def _mask_email(email: str) -> str:
    """邮箱脱敏"""
    if '@' in email:
        name, domain = email.split('@', 1)
        if len(name) > 4:
            return f"{name[:2]}****{name[-2:]}@{domain}"
        return f"{name}@{domain}"
    return email[:2] + '****'


def _beijing_now() -> str:
    t = time.gmtime(time.time() + 8 * 3600)
    return time.strftime("%Y-%m-%d %H:%M:%S", t)


# ══════════════════════════════════════════════════════════════════
#  通知模块
# ══════════════════════════════════════════════════════════════════

def _send_tg(text: str, photo_path: str = ""):
    """发送 Telegram 文字 / 图片消息"""
    if not TG_BOT_TOKEN or not TG_CHAT_ID:
        return
    base = f"https://api.telegram.org/bot{TG_BOT_TOKEN}"
    try:
        if photo_path and os.path.isfile(photo_path):
            with open(photo_path, "rb") as f:
                r = requests.post(
                    f"{base}/sendPhoto",
                    data={"chat_id": TG_CHAT_ID, "caption": text},
                    files={"photo": f},
                    timeout=15,
                )
        else:
            r = requests.post(
                f"{base}/sendMessage",
                json={"chat_id": TG_CHAT_ID, "text": text},
                timeout=10,
            )
        if r.status_code == 200:
            print("📩 Telegram 通知发送成功")
        else:
            print(f"⚠️ Telegram 通知失败: {r.text}")
    except Exception as e:
        print(f"⚠️ Telegram 异常: {e}")


def _send_wxpush(title: str, content: str):
    """Server酱推送"""
    if not WXPUSH_SPT:
        return
    url = f"https://sctapi.ftqq.com/{WXPUSH_SPT}.send"
    try:
        r = requests.post(url, data={"title": title, "desp": content}, timeout=10)
        if r.status_code == 200 and r.json().get("data", {}).get("errno", -1) == 0:
            print("📩 Server酱 通知发送成功")
        else:
            print(f"⚠️ Server酱 通知失败: {r.text}")
    except Exception as e:
        print(f"⚠️ Server酱 异常: {e}")


def _send_bark(title: str, body: str):
    """Bark 推送（iOS）"""
    if not BARK_URL:
        return
    url = BARK_URL.rstrip("/") + f"/{requests.utils.quote(title)}/{requests.utils.quote(body)}"
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            print("📩 Bark 通知发送成功")
        else:
            print(f"⚠️ Bark 通知失败: {r.text}")
    except Exception as e:
        print(f"⚠️ Bark 异常: {e}")


def _send_dingtalk(text: str):
    """钉钉机器人推送"""
    if not DINGTALK_TOKEN:
        return
    url = f"https://oapi.dingtalk.com/robot/send?access_token={DINGTALK_TOKEN}"
    payload = {
        "msgtype": "text",
        "text": {"content": text},
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code == 200 and r.json().get("errcode") == 0:
            print("📩 钉钉 通知发送成功")
        else:
            print(f"⚠️ 钉钉 通知失败: {r.text}")
    except Exception as e:
        print(f"⚠️ 钉钉 异常: {e}")


def notify(icon: str, status: str, detail: str = "", email: str = "", photo: str = ""):
    """统一通知入口，同时推送所有已配置渠道"""
    masked = _mask_email(email) if email else ""
    now    = _beijing_now()

    text = (
        f"🇫🇷 katabump 续期通知\n\n"
        f"{icon} {status}\n"
        + (f"👤 续期账户: {masked}\n" if masked else "")
        + (f"📝 详情: {detail}\n" if detail else "")
        + f"⏱️ 执行时间: {now}"
    )

    _send_tg(text, photo)
    _send_wxpush(f"katabump {status}", text)
    _send_bark(f"katabump {status}", f"{masked} {detail}")
    _send_dingtalk(text)


def notify_summary(results: list):
    """多账号执行完毕后，推送汇总报告"""
    total   = len(results)
    success = sum(1 for r in results if r["status"] == "success")
    skipped = sum(1 for r in results if r["status"] == "skipped")
    failed  = sum(1 for r in results if r["status"] == "failed")

    lines = [
        "🇫🇷 katabump 批量续期汇总",
        f"⏱️ 执行时间: {_beijing_now()}",
        f"📊 账号总数: {total}",
        f"✅ 续期成功: {success}",
        f"⏳ 未到时间: {skipped}",
        f"❌ 续期失败: {failed}",
        "",
    ]
    for r in results:
        icon = {"success": "✅", "skipped": "⏳", "failed": "❌"}.get(r["status"], "❓")
        lines.append(f"{icon} {_mask_email(r['email'])}: {r['detail']}")

    text = "\n".join(lines)
    _send_tg(text)
    _send_wxpush("katabump 批量续期汇总", text)
    _send_bark("katabump 续期汇总", f"✅{success} ⏳{skipped} ❌{failed}")
    _send_dingtalk(text)


# ══════════════════════════════════════════════════════════════════
#  JS 注入片段
# ══════════════════════════════════════════════════════════════════

_EXPAND_JS = """
(function() {
    var ts = document.querySelector('input[name="cf-turnstile-response"]');
    if (!ts) return 'no-turnstile';
    var el = ts;
    for (var i = 0; i < 20; i++) {
        el = el.parentElement;
        if (!el) break;
        var s = window.getComputedStyle(el);
        if (s.overflow === 'hidden' || s.overflowX === 'hidden' || s.overflowY === 'hidden')
            el.style.overflow = 'visible';
        el.style.minWidth = 'max-content';
    }
    document.querySelectorAll('iframe').forEach(function(f){
        if (f.src && f.src.includes('challenges.cloudflare.com')) {
            f.style.width = '300px'; f.style.height = '65px';
            f.style.minWidth = '300px';
            f.style.visibility = 'visible'; f.style.opacity = '1';
        }
    });
    return 'done';
})()
"""

_EXISTS_JS = """
(function(){
    return document.querySelector('input[name="cf-turnstile-response"]') !== null;
})()
"""

_SOLVED_JS = """
(function(){
    var i = document.querySelector('input[name="cf-turnstile-response"]');
    return !!(i && i.value && i.value.length > 20);
})()
"""

_WININFO_JS = """
(function(){
    return {
        sx: window.screenX || 0,
        sy: window.screenY || 0,
        oh: window.outerHeight,
        ih: window.innerHeight
    };
})()
"""


# ══════════════════════════════════════════════════════════════════
#  底层工具
# ══════════════════════════════════════════════════════════════════

def js_fill_input(sb, selector: str, text: str):
    safe_text = text.replace('\\', '\\\\').replace('"', '\\"')
    sb.execute_script(f"""
    (function(){{
        var el = document.querySelector('{selector}');
        if (!el) return;
        var nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
        if (nativeInputValueSetter) {{
            nativeInputValueSetter.call(el, "{safe_text}");
        }} else {{
            el.value = "{safe_text}";
        }}
        el.dispatchEvent(new Event('input', {{ bubbles: true }}));
        el.dispatchEvent(new Event('change', {{ bubbles: true }}));
    }})()
    """)


def _activate_window():
    for cls in ["chrome", "chromium", "Chromium", "Chrome", "google-chrome"]:
        try:
            r = subprocess.run(["xdotool", "search", "--onlyvisible", "--class", cls],
                               capture_output=True, text=True, timeout=3)
            wids = [w for w in r.stdout.strip().split("\n") if w.strip()]
            if wids:
                subprocess.run(["xdotool", "windowactivate", "--sync", wids[0]],
                               timeout=3, stderr=subprocess.DEVNULL)
                time.sleep(0.2)
                return
        except Exception:
            pass
    try:
        subprocess.run(["xdotool", "getactivewindow", "windowactivate"],
                       timeout=3, stderr=subprocess.DEVNULL)
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════
#  Turnstile 处理
# ══════════════════════════════════════════════════════════════════

def handle_turnstile(sb) -> bool:
    print("🔍 处理 Cloudflare Turnstile 验证...")
    time.sleep(2)

    if sb.execute_script(_SOLVED_JS):
        print("✅ 已静默通过")
        return True

    for _ in range(3):
        try:
            sb.execute_script(_EXPAND_JS)
        except Exception:
            pass
        time.sleep(0.5)

    for attempt in range(6):
        if sb.execute_script(_SOLVED_JS):
            print(f"✅ Turnstile 通过（第 {attempt} 次尝试）")
            return True

        print(f"🖱️ 第 {attempt + 1} 次调用 uc_gui_click_captcha...")
        try:
            sb.uc_gui_click_captcha()
        except Exception as e:
            print(f"⚠️ uc_gui_click_captcha 调用异常: {e}")

        for _ in range(16):
            time.sleep(0.5)
            if sb.execute_script(_SOLVED_JS):
                print(f"✅ Turnstile 通过（第 {attempt + 1} 次尝试）")
                return True

        print(f"⚠️ 第 {attempt + 1} 次未通过，重试...")

    print("❌ Turnstile 6 次均失败")
    return False


# ══════════════════════════════════════════════════════════════════
#  登录
# ══════════════════════════════════════════════════════════════════

def login(sb, email: str, password: str) -> bool:
    print(f"🌐 打开登录页面: {BASE_URL}/auth/login")
    sb.uc_open_with_reconnect(BASE_URL + "/auth/login", reconnect_time=8)
    time.sleep(8)

    print("⏳ 等待 Cloudflare 验证通过...")
    cf_passed = False
    for i in range(30):
        page_src = sb.get_page_source() or ""
        if 'name="email"' in page_src.lower():
            cf_passed = True
            print(f"✅ Cloudflare 验证已通过（{i+1}s）")
            break
        time.sleep(1)
    if not cf_passed:
        print("⚠️ Cloudflare 验证可能未通过，继续尝试...")

    try:
        sb.wait_for_element('input[type="email"]', timeout=15)
    except Exception:
        try:
            sb.wait_for_element('input[type="Email"]', timeout=5)
        except Exception:
            cur_url    = sb.get_current_url()
            page_title = sb.get_title() or ""
            print(f"❌ 页面未加载出登录表单 | URL: {cur_url} | Title: {page_title}")
            sb.save_screenshot("login_load_fail.png")
            return False

    print("🍪 关闭可能的 Cookie 弹窗...")
    try:
        for btn in sb.find_elements("button"):
            if "Accept" in (btn.text or ""):
                btn.click()
                time.sleep(0.5)
                break
    except Exception:
        pass

    print(f"📧 填写邮箱: {_mask_email(email)}")
    js_fill_input(sb, 'input[type="email"]', email)
    time.sleep(1)

    print("🔑 填写密码...")
    js_fill_input(sb, 'input[type="password"]', password)
    time.sleep(3)

    print("⏳ 等待 Turnstile 验证框出现...")
    ts_found = False
    for i in range(10):
        if sb.execute_script(_EXISTS_JS):
            ts_found = True
            print(f"✅ 检测到 Turnstile（{i+1}s）")
            break
        time.sleep(1)

    if ts_found:
        if not handle_turnstile(sb):
            print("❌ 登录界面的 Turnstile 验证失败")
            sb.save_screenshot("login_turnstile_fail.png")
            return False
    else:
        print("ℹ️ 未检测到 Turnstile")

    print("🖱️ 敲击回车提交表单...")
    sb.press_keys('input[name="password"]', '\n')

    print("⏳ 等待登录跳转...")
    for _ in range(12):
        time.sleep(1)
        cur_url    = sb.get_current_url().split('?')[0].lower()
        page_title = sb.get_title() or ""
        if (cur_url.startswith(f"{BASE_URL}/dashboard")
                or "dashboard | katabump" in page_title.lower()):
            break

    cur_url    = sb.get_current_url().split('?')[0].lower()
    page_title = sb.get_title() or ""
    if (cur_url.startswith(f"{BASE_URL}/dashboard")
            or "dashboard | katabump" in page_title.lower()):
        print(f"✅ 登录成功！")
        return True

    print(f"❌ 登录失败，页面未跳转到账户页。(URL: {sb.get_current_url()})")
    sb.save_screenshot("login_failed.png")
    return False


# ══════════════════════════════════════════════════════════════════
#  续期流程
# ══════════════════════════════════════════════════════════════════

def _read_alert(sb) -> str:
    try:
        el = sb.find_element("div.alert", timeout=4)
        return (el.text or "").strip()
    except Exception:
        return ""


def _goto_server_detail(sb) -> bool:
    print("\n🖥️  正在进入服务器续期页...")
    time.sleep(5)

    alert_text = _read_alert(sb)
    if alert_text and "can't renew" in alert_text.lower():
        print(f"ℹ️  页面顶部提示: {alert_text}")
        return False

    selectors = [
        'a[href*="/servers/edit?id="]',
        'td a[href*="/servers/edit"]',
        'table a[href*="/servers/edit"]',
        'table td a',
    ]

    see_link = None
    for sel in selectors:
        try:
            see_link = sb.find_element(sel, timeout=8)
            print(f"✅ 通过选择器找到链接: {sel}")
            break
        except Exception:
            continue

    if see_link is None:
        print("⚠️ 选择器未命中，尝试文本匹配...")
        try:
            for a in sb.find_elements("a"):
                if (a.text or "").strip().lower() == "see":
                    see_link = a
                    print("✅ 通过文本 'See' 找到链接")
                    break
        except Exception:
            pass

    if see_link is None:
        print(f"❌ 未找到 'See' 链接 | URL: {sb.get_current_url()}")
        try:
            links = sb.find_elements("a")
            print(f"   页面共 {len(links)} 个链接:")
            for a in links[:20]:
                href = a.get_attribute("href") or ""
                txt  = (a.text or "").strip()[:30]
                if href:
                    print(f"     - [{txt}] -> {href}")
        except Exception:
            pass
        sb.save_screenshot("servers_page_fail.png")
        return False

    print("🖱️  点击 'See' 进入服务器详情页...")
    see_link.click()
    time.sleep(5)
    print(f"📄 当前页面: {sb.get_current_url()}")
    return True


def _open_renew_modal(sb) -> bool:
    print("\n🔄 查找 Renew 按钮...")
    try:
        renew_btn = sb.find_element('button[data-bs-target="#renew-modal"]', timeout=10)
    except Exception:
        try:
            renew_btn = sb.find_element('button.btn.btn-outline-primary', timeout=5)
        except Exception:
            print("❌ 未找到 Renew 按钮")
            return False

    sb.execute_script("""
        (function(){
            var btn = document.querySelector('button[data-bs-target="#renew-modal"]')
                     || document.querySelector('button.btn.btn-outline-primary');
            if (btn) btn.scrollIntoView({behavior:'smooth',block:'center'});
        })()
    """)
    time.sleep(0.8)
    renew_btn.click()
    print("🖱️ 已点击 Renew 按钮，等待确认框...")
    time.sleep(3)

    try:
        sb.find_element('div.modal.show', timeout=5)
        print("✅ Renew 模态框已弹出")
        return True
    except Exception:
        print("⚠️ 模态框未弹出")
        return False


def _submit_renew(sb):
    print("🖱️  点击模态框中的 Renew 按钮...")
    try:
        submit = sb.find_element('div.modal-footer button.btn.btn-primary', timeout=10)
        submit.click()
    except Exception:
        sb.execute_script("""
            (function(){
                var m = document.querySelector('button.btn.btn-primary');
                if (!m) return;
                var bs = m.querySelectorAll('button');
                for (var i = 0; i < bs.length; i++)
                    if (/renew/i.test(bs[i].textContent)) bs[i].click();
            })()
        """)
    time.sleep(8)


def _check_renew_result(sb) -> tuple:
    """返回 (status, detail)，status: 'success'|'skipped'|'unknown'"""
    print("\n📋 检查续期结果...")
    alert_text = _read_alert(sb)
    if not alert_text:
        time.sleep(3)
        alert_text = _read_alert(sb)

    if alert_text:
        print(f"📩 页面提示: {alert_text}")
        low = alert_text.lower()
        if "can't renew" in low or "unable" in low:
            return "skipped", alert_text
        elif any(kw in low for kw in ("renewed", "success", "extended")):
            return "success", alert_text
        else:
            return "unknown", alert_text
    else:
        print("ℹ️ 未检测到明确的提示框")
        return "unknown", "未检测到明确提示"


def renew_server(sb, email: str) -> dict:
    """
    执行续期流程，返回结果字典
    {"email": ..., "status": "success"|"skipped"|"failed"|"unknown", "detail": ...}
    """
    print("\n" + "#" * 30)
    print(f"  开始续期: {_mask_email(email)}")
    print("#" * 30)

    if not _goto_server_detail(sb):
        # 检查是否是"未到续期时间"的提示
        alert = _read_alert(sb)
        if alert and "can't renew" in alert.lower():
            notify("⏳", "未到续期时间", alert, email)
            return {"email": email, "status": "skipped", "detail": alert}
        sb.save_screenshot(f"goto_detail_fail_{hashlib.md5(email.encode()).hexdigest()[:6]}.png")
        notify("❌", "进入详情页失败", "", email)
        return {"email": email, "status": "failed", "detail": "进入详情页失败"}

    if not _open_renew_modal(sb):
        sb.save_screenshot(f"open_modal_fail_{hashlib.md5(email.encode()).hexdigest()[:6]}.png")
        notify("❌", "打开续期弹窗失败", "", email)
        return {"email": email, "status": "failed", "detail": "打开续期弹窗失败"}

    _submit_renew(sb)
    status, detail = _check_renew_result(sb)

    icon_map = {"success": "✅", "skipped": "⏳", "failed": "❌", "unknown": "ℹ️"}
    icon     = icon_map.get(status, "ℹ️")
    notify(icon, {"success": "续期成功", "skipped": "未到续期时间"}.get(status, "续期操作已执行"),
           detail, email)
    return {"email": email, "status": status, "detail": detail}


# ══════════════════════════════════════════════════════════════════
#  单账号执行（含重试）
# ══════════════════════════════════════════════════════════════════

MAX_RETRY = int(os.environ.get("MAX_RETRY", "2"))  # 失败重试次数

def run_account(email: str, password: str, sb_kwargs: dict) -> dict:
    """带重试的单账号续期"""
    for attempt in range(1, MAX_RETRY + 2):  # +2: 首次 + MAX_RETRY 次重试
        print(f"\n{'='*40}")
        print(f"账号: {_mask_email(email)}  第 {attempt} 次尝试")
        print(f"{'='*40}")
        try:
            with SB(**sb_kwargs) as sb:
                try:
                    sb.open("https://api.ip.sb/ip")
                    print(f"📍 当前出口IP: {sb.get_text('body').strip()}")
                except Exception:
                    pass

                if not login(sb, email, password):
                    print(f"❌ 登录失败（第 {attempt} 次）")
                    if attempt <= MAX_RETRY:
                        print(f"⏳ {10}s 后重试...")
                        time.sleep(10)
                        continue
                    result = {"email": email, "status": "failed", "detail": "登录失败"}
                    notify("❌", "登录失败", "", email)
                    return result

                result = renew_server(sb, email)
                if result["status"] != "failed":
                    return result

                # 续期失败，重试
                if attempt <= MAX_RETRY:
                    print(f"⏳ 续期失败，{10}s 后重试...")
                    time.sleep(10)
                    continue
                return result

        except Exception as e:
            print(f"⚠️ 账号 {_mask_email(email)} 第 {attempt} 次异常: {e}")
            if attempt <= MAX_RETRY:
                print(f"⏳ {10}s 后重试...")
                time.sleep(10)
            else:
                result = {"email": email, "status": "failed", "detail": f"异常: {e}"}
                notify("❌", f"执行异常: {e}", "", email)
                return result

    return {"email": email, "status": "failed", "detail": "超出重试次数"}


# ══════════════════════════════════════════════════════════════════
#  主入口
# ══════════════════════════════════════════════════════════════════

def main():
    print("=" * 40)
    print("   katabump 自动登录续期")
    print(f"   账号数量: {len(ACCOUNTS)}")
    print(f"   失败重试: {MAX_RETRY} 次")
    print("=" * 40)

    if not ACCOUNTS:
        print("❌ 未配置任何账号！请设置 ACCOUNTS 或 KATABUMP_EMAIL+KATABUMP_PASSWORD 环境变量。")
        return

    IS_PROXY = os.environ.get("IS_PROXY", "false").lower() == "true"
    proxy_str = os.environ.get("PROXY_SERVER", "").strip() or "http://127.0.0.1:1081"
    sb_kwargs = {"uc": True, "headless": False}

    if IS_PROXY:
        print(f"🔗 挂载代理: {proxy_str}")
        sb_kwargs["proxy"] = proxy_str
    else:
        print("🌐 未使用代理，直连访问")

    results = []
    for i, acc in enumerate(ACCOUNTS, 1):
        email    = (acc.get("email") or "").strip()
        password = (acc.get("password") or "").strip()
        if not email or not password:
            print(f"⚠️ 账号 #{i} 配置不完整，跳过")
            results.append({"email": email or "(空)", "status": "failed", "detail": "配置不完整"})
            continue

        result = run_account(email, password, sb_kwargs)
        results.append(result)
        print(f"\n✔ 账号 #{i} 完成: {result['status']} — {result['detail']}")

        # 多账号时，账号间间隔一段时间避免风控
        if i < len(ACCOUNTS):
            print("⏳ 等待 15s 后处理下一个账号...")
            time.sleep(15)

    # ── 汇总 ──
    print("\n" + "=" * 40)
    print("   执行结果汇总")
    print("=" * 40)
    for r in results:
        icon = {"success": "✅", "skipped": "⏳", "failed": "❌"}.get(r["status"], "❓")
        print(f"  {icon} {_mask_email(r['email'])}: {r['detail']}")

    # 多账号或失败时发汇总
    if len(results) > 1 or any(r["status"] == "failed" for r in results):
        notify_summary(results)


if __name__ == "__main__":
    main()
