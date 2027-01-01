# .github/scripts/core/utils.py
import re
import os
import sys
import urllib.request
import logging
import datetime
import inspect
import config

# Logger chuẩn thay vì print trần
logger = logging.getLogger(__name__)

# Khắc phục đường dẫn hệ thống để nạp cấu hình chính xác
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(os.path.dirname(CURRENT_DIR))
if PARENT_DIR not in sys.path:
    sys.path.append(PARENT_DIR)

# ✅ COMPILE REGEX ONCE — Tránh recompile mỗi lần dùng
_STALE_MARKERS_REGEX = re.compile(r'từ Kyic Store|cung cấp bởi')

def clean_text(text):
    """Làm sạch khoảng trắng thừa trong chuỗi văn bản"""
    if not text:
        return ""
    return re.sub(r'\s+', ' ', str(text)).strip()


def parse_version_tuple(ver_str):
    """Chuyển chuỗi version thành tuple số để sort chính xác: '10.2.1' → (10, 2, 1)"""
    try:
        return tuple(int(x) for x in str(ver_str).split('.'))
    except Exception:
        return (0,)


def smart_truncate_description(text, max_chars=None):
    """
    Xử lý mô tả ứng dụng thông minh.
    Giữ nguyên nội dung nếu đã có chi tiết, chỉ áp dụng mặc định khi dữ liệu rỗng.

    FIX: Tách rõ 3 nhánh logic thay vì lồng nhau gây mâu thuẫn:
      1. Rỗng / quá ngắn (< 10 ký tự)  → trả về chuỗi mặc định
      2. Chứa chuỗi rác cũ             → trả về chuỗi mặc định
      3. Còn lại                        → trả về nội dung đã làm sạch
    """
    DEFAULT = "Được tổng hợp by Kyic Store."

    if not text:
        return DEFAULT

    clean = re.sub(r'[\r\n\t]+', ' ', str(text))
    clean = re.sub(r'^#+\s*', '', clean)  # bỏ tiêu đề markdown thô ở đầu (vd Stay: "# The choice…")
    clean = re.sub(r'\s+', ' ', clean).strip()

    # Nhánh 1: Quá ngắn để có ý nghĩa
    if len(clean) < 10:
        return DEFAULT

    # ✅ Nhánh 2: Chứa chuỗi rác/tự động cũ — dùng compiled regex
    if _STALE_MARKERS_REGEX.search(clean):
        return DEFAULT

    # Nhánh 3: Nội dung hợp lệ — áp dụng giới hạn ký tự nếu có
    if max_chars and len(clean) > max_chars:
        # Cắt tại ranh giới từ, không cắt giữa chừng
        truncated = clean[:max_chars].rsplit(' ', 1)[0]
        return truncated + "…"

    return clean


def format_permissions(raw_data):
    """Phân tích cấu trúc quyền hạn (Permissions) an toàn từ file cấu hình của App"""
    formatted_dict = {}
    if not raw_data:
        return formatted_dict
    try:
        if isinstance(raw_data, dict):
            for k, v in raw_data.items():
                clean_k = clean_text(k)
                clean_v = clean_text(v)
                if clean_k:
                    if not clean_v:
                        clean_v = f"Ứng dụng yêu cầu quyền truy cập {clean_k}."
                    formatted_dict[clean_k] = clean_v

        elif isinstance(raw_data, list):
            for item in raw_data:
                if isinstance(item, dict):
                    for k, v in item.items():
                        clean_k = clean_text(k)
                        clean_v = clean_text(v) if v else f"Ứng dụng yêu cầu quyền truy cập {clean_k}."
                        if clean_k:
                            formatted_dict[clean_k] = clean_v
                elif isinstance(item, str):
                    clean_item = clean_text(item)
                    if clean_item:
                        display_name = config.PERM_MAPPING.get(clean_item, clean_item)
                        formatted_dict[display_name] = f"Ứng dụng yêu cầu quyền truy cập {display_name}."

    except Exception as e:
        logger.warning(f"⚠️ Lỗi xử lý cấu trúc quyền hạn: {e}")

    return formatted_dict


def to_direct_url(url):
    """
    Đổi link ảnh/tệp "trang chia sẻ" thành link TRỰC TIẾP để Sileo/Cydia/Zebra/Feather/ESign… đọc được.
    Hỗ trợ: GitHub (blob/raw), Gist, Google Drive, Dropbox, OneDrive/SharePoint/1drv.ms, Imgur.
    Link đã trực tiếp (raw.githubusercontent, release, đuôi ảnh…) giữ nguyên. Ký tự lạ/dấu cách được mã hoá %XX.
    """
    import base64, urllib.parse as up
    if not url or not isinstance(url, str):
        return ""
    u = url.strip()
    if not u.lower().startswith("http"):
        return u
    pr = up.urlparse(u)
    host, path, q = pr.netloc.lower(), pr.path, up.parse_qs(pr.query)
    out = None

    if host in ("github.com", "www.github.com"):
        m = re.match(r'^/([^/]+)/([^/]+)/(?:blob|raw)/(.+)$', path)       # /user/repo/blob|raw/<branch>/<path>
        if m:
            out = f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/{m.group(3)}"
    elif host == "gist.github.com":
        m = re.match(r'^/([^/]+)/([0-9a-f]+)/?$', path)
        if m:
            out = f"https://gist.githubusercontent.com/{m.group(1)}/{m.group(2)}/raw"
    elif host in ("drive.google.com", "docs.google.com"):
        m = re.search(r'/d/([\w-]+)', path) or None
        fid = m.group(1) if m else (q.get("id") or [None])[0]
        if fid:
            out = f"https://lh3.googleusercontent.com/d/{fid}"            # ổn định cho ảnh, không cần xác nhận virus-scan
    elif host.endswith("dropbox.com") and host != "dl.dropboxusercontent.com":
        keep = {k: v for k, v in q.items() if k not in ("dl", "raw")}
        out = up.urlunparse(("https", "dl.dropboxusercontent.com", path, "", up.urlencode(keep, doseq=True), ""))
    elif host == "1drv.ms" or host.endswith("onedrive.live.com") or host.endswith("sharepoint.com") or host.endswith("-my.sharepoint.com"):
        tok = base64.urlsafe_b64encode(u.encode()).decode().rstrip("=")   # API "shares" nhận mọi dạng link chia sẻ OneDrive
        out = f"https://api.onedrive.com/v1.0/shares/u!{tok}/root/content"
    elif host in ("imgur.com", "www.imgur.com") and re.match(r'^/[A-Za-z0-9]{5,8}$', path):
        out = f"https://i.imgur.com/{path.lstrip('/')}.png"

    if out is None:
        # link thường: bỏ query theo hành vi cũ chỉ với host GitHub; host khác giữ query (có thể chứa token ảnh)
        out = u.split("?")[0].rstrip() if host.endswith("githubusercontent.com") or host.endswith("github.com") else u
    return up.quote(out, safe=":/%?=&~@!$'()*+,;-._")


def clean_github_url(url):
    """Giữ tên cũ cho mọi nơi đang gọi: nay là bộ đổi link trực tiếp đa nền tảng (xem to_direct_url)."""
    return to_direct_url(url)


_IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def _norm_name(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r'[^a-z0-9]+', '', t) or str(text).lower()


def asset_names(*names):
    """Danh sách tên ứng viên để tìm thư mục ảnh: tên hiển thị, bundle ID, đoạn cuối bundle ID (bỏ trùng/rỗng)."""
    out = []
    for n in names:
        n = str(n or "").strip()
        if not n:
            continue
        for c in (n, n.split(".")[-1] if "." in n else ""):
            if c and c not in out:
                out.append(c)
    return out


def resolve_asset_dir_multi(parent, names):
    """
    Tìm thư mục ảnh theo NHIỀU tên (tên hiển thị, bundle ID com.kyic.autoac, 'autoac'…).
    Thứ tự: khớp đúng/không phân biệt hoa-thường-dấu lần lượt từng tên → khớp chứa nhau (>=4 ký tự).
    Không thấy thì trả về tên đầu tiên (giống resolve_asset_dir).
    """
    names = [n for n in names if n]
    if not names:
        return ""
    try:
        dirs = sorted(d for d in os.listdir(parent) if os.path.isdir(os.path.join(parent, d)))
    except OSError:
        return names[0]
    for n in names:
        if n in dirs:
            return n
        w = _norm_name(n)
        for d in dirs:
            if _norm_name(d) == w:
                return d
    for n in names:
        w = _norm_name(n)
        if len(w) < 4:
            continue
        for d in dirs:
            nd = _norm_name(d)
            if len(nd) >= 4 and (w in nd or nd in w):
                return d
    return names[0]


def split_urls(raw):
    """Tách danh sách link ảnh: list / JSON / ngăn bằng dấu phẩy, chấm phẩy, xuống dòng, khoảng trắng, '|'. Chỉ giữ http(s)."""
    if not raw:
        return []
    if isinstance(raw, (list, tuple)):
        items = [str(x) for x in raw]
    else:
        s = str(raw).strip()
        items = None
        if s.startswith("["):
            try:
                import json as _j
                v = _j.loads(s)
                if isinstance(v, list):
                    items = [str(x) for x in v]
            except Exception:
                pass
        if items is None:
            items = re.split(r'[\s,;|]+', s.strip("[]"))
    out = []
    for u in items:
        u = u.strip().strip("\"'")
        if u.startswith("http") and u not in out:
            out.append(u)
    return out


def resolve_asset_dir(parent, name):
    """Tìm thư mục ảnh của <name> không phân biệt hoa/thường/dấu/khoảng trắng. Trả về tên thư mục thật (hoặc name nếu chưa có)."""
    try:
        if os.path.isdir(os.path.join(parent, name)):
            return name
        want = _norm_name(name)
        for d in sorted(os.listdir(parent)):
            if os.path.isdir(os.path.join(parent, d)) and _norm_name(d) == want:
                return d
    except OSError:
        pass
    return name


def scan_local_images(folder):
    """
    Quét THƯ MỤC ảnh, không cần đặt tên đúng chuẩn. Trả về {"banner","video","screens"} (tên file).
    - banner: file có chữ 'banner'; video: .mp4 đầu tiên;
    - screens: mọi ảnh còn lại (trừ icon/logo/banner), sắp xếp theo số trong tên (1,2,…,10).
    """
    res = {"banner": None, "video": None, "screens": []}
    try:
        files = os.listdir(folder)
    except OSError:
        return res
    def nat(f):
        return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', f)]
    shots = []
    for f in sorted(files, key=nat):
        low = f.lower()
        if low.endswith(".mp4") and not res["video"]:
            res["video"] = f
        elif low.endswith(_IMG_EXTS):
            if "banner" in low:
                res["banner"] = res["banner"] or f
            elif not any(k in low for k in ("icon", "logo")):
                shots.append(f)
    res["screens"] = shots[:15]
    return res


def download_resource_to_local(url, target_path):
    """
    Tải tài nguyên từ xa về máy ảo lưu trữ, có xử lý file tạm độc lập.

    ✅ OPTIMIZED: 
    - Exception handling gom lại 1 chỗ (không lồng try-except)
    - Kiểm tra kích thước file sau khi tải
    - Tránh lưu file rỗng (0 bytes)
    """
    url = to_direct_url(url)
    if not url or not url.startswith("http"):
        return False

    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    temp_path = target_path + ".tmp"

    try:
        logger.info(f"📥 Đang tải: {os.path.basename(target_path)}")
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15'}
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            with open(temp_path, 'wb') as f:
                f.write(response.read())

        # ✅ Từ chối file rỗng
        if not os.path.exists(temp_path) or os.path.getsize(temp_path) == 0:
            logger.warning(f"⚠️ File tải về rỗng (0 bytes), bỏ qua: {os.path.basename(target_path)}")
            os.remove(temp_path) if os.path.exists(temp_path) else None
            return False

        os.replace(temp_path, target_path)
        if target_path.lower().endswith((".png", ".jpg", ".jpeg")):
            from . import media   # ảnh tải về (vd App Store trả webp/png nhưng lưu .jpg) → ghi lại đúng định dạng
            kind = "icon" if os.path.dirname(target_path).rstrip("/").endswith("icons") else "shot"
            if not media.fix_in_place(target_path, kind):
                os.remove(target_path)
                return False
        return True

    except Exception as e:
        logger.error(f"❌ Thất bại khi tải file {os.path.basename(target_path)}: {e}")
        # ✅ Cleanup temp file (gom lại 1 chỗ)
        try:
            os.remove(temp_path)
        except Exception:
            pass
        return False


def get_default_assets(asset_name):
    return f"{config.RAW_URL.rstrip('/')}/data/default/{asset_name}.png"


def get_default_screens():
    return config.get_default_screenshots()
    
    
def clean_string_for_match(text):
    """Chuẩn hóa chuỗi để so khớp tên tweak/file"""
    if not text:
        return ""
    # Chuyển thành chữ thường và xóa khoảng trắng dư thừa
    return str(text).lower().strip()
