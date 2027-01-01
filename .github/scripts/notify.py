# version: 2.1.1 | 2027-01-01 | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) | trước đó 2.0.0: giao diện thống nhất với repo build: tiêu đề "HỆ THỐNG … THÀNH CÔNG/THẤT BẠI", vạch kẻ 22 ký tự, dòng chu trình 🔁 Build ▸ Đồng bộ ▸ Dọn dẹp, giờ kiểu "Thứ 3"; nội dung đồng bộ chuyển từ gemini.py sang đây (gemini.py nay chỉ lo AI, dùng chung với repo build); gửi có retry
# .github/scripts/notify.py
"""
notify.py — TOÀN BỘ thông báo Telegram của repo kho (tên file và giao diện giống repo build).

Chu trình hệ thống (dòng 🔁 cuối mỗi tin cho biết tin này thuộc giai đoạn nào):
  🔨 Build (repo build: notify.py)  ▸  🔄 Đồng bộ (repo này: main.py → notify.py)  ▸  🧹 Dọn dẹp (clean.py → notify.py)

Hàm công khai:
  notify_sync(processed_apps, processed_tweaks, stats)  ← main.py gọi
  notify_clean(ran_theos, ran_logs, success)             ← clean.py gọi
  notify_release(...) / notify_release_from_env()        ← main.py gọi khi trigger release
  notify_validation_failed(errors, warn_count)           ← validate_repo.py gọi khi repo hỏng → chặn push

AI: xem gemini.py (GEMINI_API_KEY…9, GEMINI_KEY_LANE=even cho repo kho, GEMINI_MODEL, MODEL_*).
"""

import os
import re
import json
import time
import datetime
import logging
import urllib.request
import urllib.error

import config
import gemini
import data as _data

logger = logging.getLogger(__name__)

DIV = "─" * 22      # đủ ngắn để không xuống dòng trên màn hình điện thoại (giống repo build)
STAGES = (("build", "Build"), ("sync", "Đồng bộ"), ("clean", "Dọn dẹp"))


def flow(current):
    """Dòng chu trình dùng CHUNG ở cả hai repo: giai đoạn hiện tại in đậm trong ngoặc vuông."""
    return "🔁 " + " ▸ ".join(f"<b>[{label}]</b>" if key == current else label for key, label in STAGES)


def title(icon, task, ok=True):
    """Tiêu đề thống nhất: '<icon> HỆ THỐNG <TÁC VỤ> THÀNH CÔNG|THẤT BẠI'."""
    return f"{icon} <b>HỆ THỐNG {task} {'THÀNH CÔNG' if ok else 'THẤT BẠI'}</b>"


_CACHED_TIME_STR = None


def get_vietnamese_time():
    """Giờ Việt Nam (UTC+7), tính một lần mỗi lượt chạy: '19:48 Chủ Nhật 13/12/2026'."""
    global _CACHED_TIME_STR
    if _CACHED_TIME_STR is None:
        days = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ Nhật"]
        now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)
        _CACHED_TIME_STR = f"{now.strftime('%H:%M')} {days[now.weekday()]} {now.strftime('%d/%m/%Y')}"
    return _CACHED_TIME_STR


_HTML_ESCAPE_TABLE = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;"})


def esc(text):
    return str(text or "").translate(_HTML_ESCAPE_TABLE)


_esc = esc   # tên cũ — giữ cho các file khác nếu có dùng


def _fmt_size(b):
    if not b or b <= 0:
        return "?"
    for unit in ["B", "KB", "MB", "GB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} GB"


def _send(html, inline_button=None):
    """Gửi Telegram, thử lại tối đa 4 lần khi mạng lỗi / 429 / 5xx. Không bao giờ ném lỗi ra ngoài."""
    token = os.getenv("TELEGRAM_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_TO", "").strip()
    if not token or not chat_id:
        logger.warning("⚠️ Thiếu TELEGRAM_TOKEN hoặc TELEGRAM_TO — bỏ qua gửi.")
        return False
    payload = {"chat_id": chat_id, "text": html, "parse_mode": "HTML", "disable_web_page_preview": True}
    if inline_button:
        payload["reply_markup"] = {"inline_keyboard": [[inline_button]]}
    body = json.dumps(payload).encode("utf-8")
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for i in range(4):
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                if json.loads(resp.read().decode()).get("ok"):
                    logger.info("📨 Đã gửi thông báo Telegram.")
                    return True
                return False
        except urllib.error.HTTPError as e:
            logger.error(f"❌ Telegram HTTP {e.code}: {e.reason}")
            if e.code < 500 and e.code != 429:
                return False
        except Exception as e:
            logger.error(f"❌ Telegram lỗi: {e}")
        if i < 3:
            time.sleep(2 ** (i + 1))
    return False


# ── Loại 1: Thông báo đồng bộ repo (giai đoạn 2 của chu trình) ────────────────

def _inventory_lines():
    try:
        inv = _data.scan_repo_inventory(".") or {}
    except Exception as e:
        logger.warning(f"⚠️ scan_repo_inventory lỗi: {e}")
        inv = {}
    img = sum(inv.get(x, 0) for x in ("png", "jpg", "jpeg", "gif", "svg", "webp"))
    yml = inv.get("yml", 0) + inv.get("yaml", 0)
    pkg = sum(inv.get(x, 0) for x in ("ipa", "deb", "dylib", "so"))
    detail = f"DEB {inv.get('deb', 0)} · IPA {inv.get('ipa', 0)}"
    if inv.get("dylib", 0):
        detail += f" · DYLIB {inv['dylib']}"
    return img, inv.get("json", 0), yml, pkg, detail


def notify_sync(processed_apps, processed_tweaks, stats=None):
    """Sinh mô tả bằng AI (nếu có khoá) → gửi tổng kết đồng bộ."""
    event = (os.getenv("GITHUB_EVENT_NAME") or "push").lower()
    manual = event in ("workflow_dispatch", "release")
    if stats and len(stats) == 4:
        total_apps, apps_size, total_tweaks, tweaks_size = stats
    else:
        total_apps, total_tweaks = len(processed_apps or []), len(processed_tweaks or [])
        apps_size = tweaks_size = "đã cập nhật"

    raw = [f"App: {a}" for a in (processed_apps or [])] + [f"Tweak: {t}" for t in (processed_tweaks or [])]
    raw_desc = ", ".join(raw) if raw else "Tối ưu hóa hệ thống & Bảo trì định kỳ"
    img, n_json, yml, pkg, detail = _inventory_lines()

    ai_desc = ai_note = ""
    if gemini.has_keys():
        logger.info("🤖 Đang kết nối Gemini để tóm tắt thay đổi...")
        out = gemini.text(
            "Bạn là AI quản trị kho ứng dụng Kyic Store.\n"
            f"Ngữ cảnh: {'Hành động thủ công' if manual else 'Hệ thống tự động'}\n"
            f"Tài nguyên vừa thay đổi: {raw_desc}\n"
            f"Thống kê: Apps={total_apps}, Tweaks={total_tweaks}, IMG={img}, JSON={n_json}, PKG={pkg}\n"
            "Viết 2 đoạn ngắn cách nhau bằng '|': [Mô_tả] | [Nhận_xét]\n"
            "Mô_tả: 1 câu nêu đúng thay đổi, dưới 2 dòng. Nhận_xét: dưới 15 từ, kết thúc bằng 1 emoji.\n"
            "Không markdown.", "smart", 300)
        if out and "|" in out:
            ai_desc, ai_note = (p.strip() for p in out.split("|", 1))
    if not ai_desc:
        ai_desc = f"Đã cập nhật {len(raw)} mục trong kho." if raw else "Bảo trì định kỳ, không có gói nào thay đổi."
    if not ai_note:
        ai_note = "Hệ thống đã đồng bộ dữ liệu thành công ✨"

    # Dựng bằng "\n".join(danh sách dòng) để KHÔNG thể mất xuống dòng khi sửa file trên điện thoại.
    lines = [
        title("🔄", "ĐỒNG BỘ"), DIV,
        f"📱 <b>Ứng dụng:</b> {total_apps} · {esc(apps_size)}",
        f"📦 <b>Tinh chỉnh:</b> {total_tweaks} · {esc(tweaks_size)}",
        f"🏗 <b>Kho:</b> IMG {img} · JSON {n_json} · YML {yml}",
        f"📚 <b>Gói:</b> {pkg} ({detail})",
        "⚡ <b>Trạng thái:</b> Bảo trì hoàn tất",
        "", "📝 <b>Mô tả cập nhật</b>", DIV,
    ]
    changed = []
    if processed_apps:
        changed.append("📱 " + ", ".join(esc(x) for x in list(processed_apps)[:6]))
    if processed_tweaks:
        changed.append("🔧 " + ", ".join(esc(x) for x in list(processed_tweaks)[:6]))
    if changed:
        lines.append("🆕 <b>Cập nhật:</b> " + " · ".join(changed))
    lines += [f"📄 {esc(ai_desc)}", f"💬 {esc(ai_note)}", DIV, flow("sync"),
              f"⏰ <b>Thời gian:</b> <code>{get_vietnamese_time()}</code>"]

    # workflow dùng hai biến này cho nội dung commit
    github_env = os.getenv("GITHUB_ENV")
    if github_env:
        try:
            short = raw_desc[:117] + "..." if len(raw_desc) > 117 else raw_desc
            with open(github_env, "a", encoding="utf-8") as f:
                f.write(f"repo_describe<<EOF\n{short}\nEOF\n")
                f.write(f"AI_DESC<<EOF\n{ai_note}\nEOF\n")
        except Exception as e:
            logger.warning(f"⚠️ Không ghi GITHUB_ENV: {e}")

    _send("\n".join(lines), inline_button={"text": "🌐 Thêm Nguồn Kyic Store", "url": "https://2kgt.github.io/"})


# ── Loại 2: Thông báo dọn dẹp repo (giai đoạn 3 — clean.py) ───────────────────

def _clean_message(run_theos, run_logs, success, stats=None, error="", run_pages=False):
    """Nội dung tin dọn dẹp — hàm này GIỐNG HỆT ở repo build và repo kho."""
    stats = stats or {}
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    lines = [title("🧹", "DỌN DẸP", bool(success)), DIV]
    if repo:
        lines.append(f"📦 <b>Repo:</b> <code>{esc(repo)}</code>")
    if run_theos:
        t = stats.get("theos_removed")
        lines.append("🧩 <b>Theos ghost:</b> " + ("đã gỡ khỏi repo" if t else "đã sạch từ trước" if t is False else "—"))
    if run_pages:
        extra = f" · lỗi {stats['pages_runs_failed']}" if stats.get("pages_runs_failed") else ""
        lines.append(f"🌐 <b>Pages runs:</b> xoá {stats.get('pages_runs', 0)}{extra}")
        extra = f" · lỗi {stats['pages_deploys_failed']}" if stats.get("pages_deploys_failed") else ""
        lines.append(f"🚀 <b>Pages deploy:</b> xoá {stats.get('pages_deploys', 0)} (giữ bản đang chạy){extra}")
    if run_logs:
        if "commits_before" in stats:
            lines.append(f"🧽 <b>Lịch sử commit:</b> {stats['commits_before']} → 1")
        else:
            lines.append("🧽 <b>Lịch sử commit:</b> đã reset")
        if "runs_deleted" in stats:
            extra = f" · lỗi {stats['runs_failed']}" if stats.get("runs_failed") else ""
            lines.append(f"🗑️ <b>Workflow runs:</b> xoá {stats['runs_deleted']}/{stats.get('runs_total', stats['runs_deleted'])}{extra}")
        if "caches_deleted" in stats:
            lines.append(f"🗄️ <b>Cache Actions:</b> xoá {stats['caches_deleted']}"
                         + (f" · giải phóng {_fmt_bytes(stats['cache_bytes'])}" if stats.get("cache_bytes") else ""))
    if not (run_theos or run_logs or run_pages):
        lines.append("🛠️ Không có tác vụ nào được chọn")
    lines.append("⚡ <b>Trạng thái:</b> " + ("Dọn dẹp hoàn tất" if success else "Có lỗi khi dọn dẹp"))
    if not success and error:
        lines += ["", "📝 <b>Chi tiết lỗi</b>", f"🔴 <code>{esc(str(error)[:300])}</code>"]
    foot = f"⏰ <b>Thời gian:</b> <code>{get_vietnamese_time()}</code>"
    if stats.get("elapsed"):
        foot += f" · ⏱️ {stats['elapsed']:.0f}s"
    lines += [DIV, flow("clean"), foot]
    return "\n".join(lines)


def _fmt_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def notify_clean(run_theos, run_logs, success, stats=None, error="", run_pages=False):
    """Báo kết quả dọn dẹp — nhận số liệu thật từ clean.py (clean.py dùng chung với repo build)."""
    repo = os.getenv("GITHUB_REPOSITORY", "")
    run_id = os.getenv("GITHUB_RUN_ID", "")
    server = os.getenv("GITHUB_SERVER_URL", "https://github.com")
    button = {"text": "📜 Xem log", "url": f"{server}/{repo}/actions/runs/{run_id}"} if repo and run_id else None
    return _send(_clean_message(run_theos, run_logs, success, stats, error, run_pages), inline_button=button)


# ── Loại 2b: Cảnh báo repo hỏng — đã CHẶN push (validate_repo.py) ─────────────

def notify_validation_failed(errors, warn_count=0):
    repo = os.getenv("GITHUB_REPOSITORY", "")
    run_id = os.getenv("GITHUB_RUN_ID", "")
    server = os.getenv("GITHUB_SERVER_URL", "https://github.com")
    lines = [title("🛑", "KIỂM TRA", False), DIV,
             "⚡ <b>Trạng thái:</b> Repo lỗi — đã CHẶN push",
             "", "📝 <b>Chi tiết lỗi</b>", DIV]
    for e in list(errors)[:8]:
        lines.append(f"🔴 <code>{esc(str(e)[:160])}</code>")
    if len(errors) > 8:
        lines.append(f"… và {len(errors) - 8} lỗi khác")
    lines += [f"⚠️ <b>Cảnh báo:</b> {warn_count}",
              "📌 Dữ liệu trên cloud KHÔNG bị thay đổi.",
              DIV, flow("sync"), f"⏰ <b>Thời gian:</b> <code>{get_vietnamese_time()}</code>"]
    button = {"text": "🔍 Xem log lượt chạy", "url": f"{server}/{repo}/actions/runs/{run_id}"} if repo and run_id else None
    _send("\n".join(lines), inline_button=button)


# ── Loại 3: Thông báo phát hành phiên bản (release trigger) ──────────────────

def notify_release(tag, release_name, body, assets, release_url="", repo_name=""):
    """Tin phát hành, thứ tự: Ứng dụng → Phiên bản → Bundle → Tweak → Repo → ghi chú (bỏ dòng lặp) → tệp."""
    ver_re = re.compile(r"v?[0-9]+(?:[.][0-9]+)+")
    m = ver_re.search(tag or "") or ver_re.search(release_name or "")
    shown_ver = m.group(0) if m else (tag or "unknown")
    if not shown_ver.startswith("v") and m:
        shown_ver = "v" + shown_ver
    bundle = tweak = ""
    keep = []
    for ln in (body or "").strip().splitlines():
        t = ln.strip()
        if t.startswith("📱 Ứng dụng"):                      # đã có ở đầu tin: chỉ lấy bundle ID
            mb = re.search(r"\(([A-Za-z0-9.\-]+)\)\s*$", t)
            bundle = mb.group(1) if mb else ""
        elif t.startswith("🧩 Tweak đã tiêm"):
            tweak = t.split(":", 1)[-1].strip()
        elif t.startswith(("Cập nhật ", "Đầu ra:", "Đóng gói tự động")):
            continue
        else:
            keep.append(ln.rstrip())
    while keep and not keep[0].strip():
        keep.pop(0)
    notes, size = [], 0
    for ln in keep:                                          # cắt ở ranh giới dòng, không cắt giữa câu
        if size + len(ln) > 700:
            notes.append("…")
            break
        notes.append(ln)
        size += len(ln) + 1
    notes = "\n".join(notes).strip()
    lines = [title("🚀", "PHÁT HÀNH"), DIV,
             f"📱 <b>Ứng dụng:</b> {esc(release_name or tag or 'New Release')}",
             f"⏲️ <b>Phiên bản:</b> <code>{esc(shown_ver)}</code>"]
    if bundle:
        lines.append(f"🆔 <b>Bundle ID:</b> <code>{esc(bundle)}</code>")
    if tweak:
        lines.append(f"🧩 <b>Tweak đã tiêm:</b> {esc(tweak)}")
    if repo_name:
        lines.append(f"📦 <b>Repo:</b> <code>{esc(repo_name)}</code>")
    lines += ["", "📋 <b>Ghi chú phát hành</b>", DIV, esc(notes) if notes else "<i>Không có ghi chú.</i>"]
    if assets:
        lines += ["", f"📎 <b>Tệp đính kèm ({len(assets)})</b>", DIV]
        for a in assets[:10]:
            lines.append(f"• <code>{esc(a.get('name', 'unknown'))}</code> — {_fmt_size(a.get('size', 0))} · {a.get('download_count', 0)} lượt tải")
        if len(assets) > 10:
            lines.append(f"<i>… và {len(assets) - 10} tệp khác</i>")
    lines += [DIV, flow("sync"), f"⏰ <b>Thời gian:</b> <code>{get_vietnamese_time()}</code>"]
    _send("\n".join(lines), inline_button={"text": "🔗 Xem Release trên GitHub", "url": release_url} if release_url else None)


# ── Auto-detect release và gọi notify_release() từ env ───────────────────────

def notify_release_from_env():
    """
    Đọc toàn bộ thông tin release từ env vars (yml inject),
    gọi GitHub API lấy danh sách assets, rồi gửi thông báo.
    Được main.py gọi khi GITHUB_EVENT_NAME == 'release'.
    """
    token      = os.getenv("GITHUB_TOKEN", "").strip()
    repo       = os.getenv("GITHUB_REPOSITORY", "")
    tag        = os.getenv("RELEASE_TAG", "")
    name       = os.getenv("RELEASE_NAME", tag)
    body       = os.getenv("RELEASE_BODY", "")
    release_id = os.getenv("RELEASE_ID", "")
    server_url = os.getenv("GITHUB_SERVER_URL", "https://github.com")

    if not tag:
        logger.warning("⚠️ notify_release_from_env: Không có RELEASE_TAG — bỏ qua.")
        return

    release_url = f"{server_url}/{repo}/releases/tag/{tag}" if repo else ""

    # Lấy danh sách assets qua GitHub API
    assets = []
    if release_id and token and repo:
        try:
            api_url = f"https://api.github.com/repos/{repo}/releases/{release_id}/assets"
            req = urllib.request.Request(api_url)
            req.add_header("Authorization", f"Bearer {token}")
            req.add_header("Accept", "application/vnd.github+json")
            with urllib.request.urlopen(req, timeout=10) as resp:
                assets = json.loads(resp.read().decode())
        except Exception as e:
            logger.warning(f"⚠️ Không lấy được assets: {e}")

    notify_release(
        tag=tag,
        release_name=name,
        body=body,
        assets=assets,
        release_url=release_url,
        repo_name=repo,
    )