# version: 1.1.1 | 2026-12-25 | sửa: dấu ngăn '━━ Cập nhật tự động ━━' (deb_desc.py) không được nhận → mô tả sản phẩm rỗng/lẫn khối cập nhật; nhận mục 'Chú ý'/'Ghi chú'; nhận dòng 'Yêu cầu: iOS …' | trước đó 1.1.0 | 2026-12-25 | mô tả đưa lên repo gọn theo mục (Mới/Sửa lỗi · Hỗ trợ · Hệ sinh thái · Tích hợp · Phát hành); bỏ dòng hook (chỉ dành cho bot); lọc câu commit mặc định kiểu 'Add files via upload'; nhận thêm dòng 'iOS: …' | trước đó 1.0.0 | 2026-12-18 | Chuẩn hoá nội dung hiển thị dùng chung cho dylib / deb / ipa: tinh gọn mô tả + "Có gì mới", thống nhất nhà phát triển, phiên bản, loại tệp
# .github/scripts/core/describe.py
"""
Một nơi duy nhất quyết định cách HIỂN THỊ nội dung cho cả 3 loại gói (dylib, deb, ipa):

  • split_product_note(text) : tách "mô tả sản phẩm" khỏi khối "—— Cập nhật tự động ——" / ghi chú phát hành
  • tidy_note(text, name, ver, fmt): viết lại ghi chú phát hành thành danh sách thay đổi thật + vài dòng thông tin ngắn
  • developer(author)        : chuẩn hoá "Nhà phát triển" (bỏ <email>, gộp Kyic Store/Kyic storage về tên nguồn)
  • clean_version(ver)       : bỏ hậu tố kiến trúc dính vào số phiên bản ("2.1.191-iphoneos" → "2.1.191")
  • file_type(kind, arch)    : "Dylib" / "Deb · Rootless" / "IPA"
  • detail_rows(...)         : các hàng "Thông tin chi tiết" thống nhất (cùng nhãn, cùng thứ tự)

Không import config (tránh vòng import) — hằng số tên nguồn do nơi gọi truyền vào.
"""
import re

DEFAULT_SOURCE = "Kyic storage"

# ── Nhận diện dòng thông tin (meta) trong ghi chú do workflow build sinh ra ───────────────────────────
_META = {
    "best":  re.compile(r"^hỗ trợ tốt nhất\s*:\s*(.+)$", re.I),
    "eco":   re.compile(r"^hệ sinh thái\s*:\s*(.+)$", re.I),
    "integ": re.compile(r"^tích hợp\s*:\s*(.+)$", re.I),
    "date":  re.compile(r"^phát hành\s*:\s*(.+)$", re.I),
    "arch":  re.compile(r"^kiến trúc\s*:\s*(.+)$", re.I),
    "ios":   re.compile(r"^(?:yêu cầu(?: ios)?|ios tối thiểu|ios)\s*:\s*(.+)$", re.I),
    "hook":  re.compile(r"^(không phát hiện hook|hook\b|phát hiện hook).*$", re.I),
}
_SECTIONS = {
    "cải tiến": ("🔧", "Cải tiến"), "mới": ("✨", "Mới"), "tính năng mới": ("✨", "Mới"),
    "tính năng": ("✨", "Mới"), "thêm mới": ("✨", "Mới"), "sửa lỗi": ("🐛", "Sửa lỗi"),
    "fix": ("🐛", "Sửa lỗi"), "fixes": ("🐛", "Sửa lỗi"), "fixed": ("🐛", "Sửa lỗi"),
    "thay đổi": ("🔧", "Thay đổi"), "changes": ("🔧", "Thay đổi"), "changelog": ("🔧", "Thay đổi"),
    "what's new": ("🔧", "Thay đổi"), "lưu ý": ("⚠️", "Lưu ý"),
    "chú ý": ("⚠️", "Chú ý"), "ghi chú": ("📝", "Ghi chú"),
}
_SEP = re.compile(r"^\W*[—–\-=_~━─═▬]{2,}\s*(.*?)\s*[—–\-=_~━─═▬]{2,}\W*$")
_SEP_WORDS = re.compile(r"cập nhật tự động|có gì mới|ghi chú phát hành|release note|changelog", re.I)
_BULLET = re.compile(r"^[-•·*▪▸►‣]\s+(.*\S)\s*$")
_NOISE = re.compile(
    r"^(cập nhật|update[d]?|nâng cấp|release)( lên| to)?( phiên bản| version| bản| ver)?\s*v?\d[\w.\-]*\.?$", re.I)
_DATE = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")
# Câu commit mặc định của GitHub / Working Copy — không phải nội dung thay đổi, không đưa lên repo
_COMMIT_NOISE = re.compile(
    r"^(add|added|create|created|upload|uploaded|delete|deleted|update|updated|rename|renamed|move|moved)\b"
    r"(\s+(files?|folders?|new files?|\S+\.\w{1,6}))?(\s+(via|using|with)\s+(upload|github|web|working copy))?\.?$"
    r"|^(initial commit|auto[- ]?(sync|commit|build)\b.*|merge (branch|pull request)\b.*)$", re.I)


def _lines(text):
    return str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _strip_lead(s):
    """Bỏ emoji/ký hiệu đầu dòng, giữ chữ (kể cả tiếng Việt)."""
    return re.sub(r"^[^\w(\[]+", "", s).strip()


def is_note(text):
    """True nếu đoạn văn có dạng ghi chú phát hành do workflow sinh (có mục/dòng meta), không phải mô tả sản phẩm."""
    for raw in _lines(text):
        s = _strip_lead(raw.strip())
        if not s:
            continue
        if any(p.match(s) for p in _META.values()):
            return True
        if s.rstrip(":").lower() in _SECTIONS:
            return True
    return False


def split_product_note(text):
    """
    (mô_tả_sản_phẩm, ghi_chú). Cắt tại dòng ngăn kiểu '—— Cập nhật tự động ——'.
    Không có dòng ngăn: nếu cả đoạn là ghi chú phát hành → mô tả rỗng, toàn bộ là ghi chú.
    """
    lines = _lines(text)
    for i, raw in enumerate(lines):
        m = _SEP.match(raw.strip())
        if m and _SEP_WORDS.search(m.group(1) or ""):
            return "\n".join(lines[:i]).strip(), "\n".join(lines[i + 1:]).strip()
    t = str(text or "").strip()
    return ("", t) if is_note(t) else (t, "")


def product_text(text):
    """Chỉ phần mô tả sản phẩm (bỏ khối cập nhật tự động / ghi chú)."""
    return split_product_note(text)[0]


# ── Phân tích ghi chú ────────────────────────────────────────────────────────────────────────────────
def parse_note(text, name="", ver=""):
    """→ {'sections': [(icon, label, [items])], 'meta': {best,eco,integ,hook,date,arch}, 'free': [..]}"""
    meta, sections, free = {}, {}, []
    order = []
    cur = None
    title_re = None
    if name:
        title_re = re.compile(
            rf"^{re.escape(str(name))}\s+v?\d[\w.\-]*(?:\s*[—–\-]\s*(\d{{1,2}}/\d{{1,2}}/\d{{4}}))?\s*$", re.I)

    def add(key, item):
        item = item.strip().rstrip(";")
        if not item or _NOISE.match(item) or _COMMIT_NOISE.match(item):
            return
        if key not in sections:
            sections[key] = []
            order.append(key)
        if item.lower() not in (x.lower() for x in sections[key]):
            sections[key].append(item)

    for raw in _lines(text):
        l = raw.strip()
        if not l or _SEP.match(l):
            continue
        b = _BULLET.match(l)
        if b:
            add(cur or ("🔧", "Thay đổi"), b.group(1))
            continue
        s = _strip_lead(l)
        if not s:
            continue
        hit = None
        for k, p in _META.items():
            m = p.match(s)
            if m:
                hit = (k, (m.group(1) if m.groups() and k != "hook" else s))
                break
        if hit:
            meta.setdefault(hit[0], hit[1].strip())
            cur = None
            continue
        sec = _SECTIONS.get(s.rstrip(":").lower())
        if sec:
            cur = sec
            continue
        tm = title_re.match(s) if title_re else None
        if tm:
            if tm.group(1):
                meta.setdefault("date", tm.group(1))
            continue
        if cur:
            add(cur, s)
        else:
            free.append(s)
    return {
        "sections": [(k[0], k[1], sections[k]) for k in order],
        "meta": meta,
        "free": free,
    }


def _short_eco(eco):
    """'Dylib (inject / sideload) · Rootful (iphoneos-arm) · …' → 'Dylib · Rootful · Roothide · Rootless'."""
    parts = [re.sub(r"\s*\([^)]*\)", "", p).strip() for p in re.split(r"\s*[·|,]\s*", eco)]
    return " · ".join(p for p in parts if p)


def _hook_line(hook):
    m = re.search(r"(\d+)\s*/\s*(\d+)", hook)
    low = hook.lower()
    if low.startswith("không phát hiện hook hỏng"):
        return f"✅ Hook ổn định ({m.group(1)}/{m.group(2)} đã khớp)" if m else "✅ Hook ổn định"
    return "⚠️ " + hook


def tidy_note(text, name="", ver="", fmt="text", with_meta=True, with_hook=False):
    """
    Viết lại ghi chú phát hành cho gọn, thống nhất:
      • bỏ dòng tiêu đề '<Tên> v1.2.3 — ngày', dòng ngăn, dòng 'Cập nhật phiên bản vX' (không mang thông tin)
      • các mục thay đổi giữ nguyên nội dung thật, gom theo nhóm (🔧 Cải tiến / 🐛 Sửa lỗi / ✨ Mới)
      • thông tin kèm theo 1 dòng mỗi loại: Hỗ trợ (iOS · YouTube) · Hệ sinh thái · Tích hợp · Phát hành
      • dòng Hook (khớp/hỏng) mặc định KHÔNG hiển thị (with_hook=False) — dành cho thông báo bot
    fmt: 'text' (JSON Feather/AltStore — hiển thị chữ thuần) | 'md' (Sileo — markdown)
    """
    p = parse_note(text, name, ver)
    out = []
    bul = "• " if fmt == "text" else "- "

    if p["sections"]:
        for icon, label, items in p["sections"]:
            head = f"{icon} {label}" if fmt == "text" else f"**{icon} {label}**"
            out.append(head)
            out.extend(bul + i for i in items)
    elif p["free"]:
        out.extend(p["free"])
    else:
        out.append(f"Cập nhật lên v{ver}." if ver else "Cập nhật phiên bản mới.")

    if with_meta:
        m = p["meta"]
        info = []
        sup = []
        if m.get("ios"):
            sup.append(m["ios"] if re.search(r"ios", m["ios"], re.I) else f"iOS {m['ios']}")
        if m.get("best"):
            sup.append(m["best"] + " (tốt nhất)")
        if sup:
            info.append("📌 Hỗ trợ: " + " · ".join(sup))
        if m.get("eco"):
            info.append(f"🧩 Hệ sinh thái: {_short_eco(m['eco'])}")
        if m.get("integ"):
            info.append(f"🔗 Tích hợp: {m['integ']}")
        d = m.get("date", "")
        d = fmt_date(d) or d
        if d:
            info.append(f"🗓️ Phát hành: {d}")
        # Dòng hook (13/22 khớp…) KHÔNG đưa lên repo — chỉ thông báo bot đọc (notify.py)
        if with_hook and m.get("hook"):
            info.append(_hook_line(m["hook"]))
        if info:
            out.append("")
            out.extend(info if fmt == "text" else [x + "  " for x in info])

    res = "\n".join(out).strip()
    return res


# ── Nhà phát triển / phiên bản / loại tệp ────────────────────────────────────────────────────────────
def developer(author, default=DEFAULT_SOURCE):
    """Chuẩn hoá 'Nhà phát triển': bỏ <email>, rỗng/Unknown/'Kyic Store'/'Kyic storage' → tên nguồn."""
    a = re.sub(r"<[^>]*>", "", str(author or "")).strip(" ,;")
    if not a or a.lower() in ("unknown", "none", "null", "n/a", "kyic") or re.fullmatch(r"(?i)kyic\s*stor(e|age)", a):
        return default
    return a


def clean_version(ver):
    """'2.1.191-iphoneos' / '1.3.1-arm64e' → '2.1.191' / '1.3.1' (kiến trúc hiển thị riêng, không dính vào phiên bản)."""
    return re.sub(r"-(iphoneos|arm64e|arm64|arm)(-.*)?$", "", str(ver or "").strip())


def scheme(arch):
    a = str(arch or "").lower()
    if a.endswith("arm64e"):
        return "Roothide"
    if a.endswith("arm64"):
        return "Rootless"
    if a.endswith("-arm") or a == "arm":
        return "Rootful"
    return ""


def file_type(kind, arch=""):
    """kind: 'dylib' | 'deb' | 'ipa' → 'Dylib · Rootful', 'Deb · Rootless', 'IPA'."""
    base = {"dylib": "Dylib", "deb": "Deb", "ipa": "IPA"}.get(str(kind).lower(), str(kind))
    sc = scheme(arch) if base != "IPA" else ""
    return f"{base} · {sc}" if sc else base


def fmt_size(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return ""
    if n <= 0:
        return ""
    if n >= 1024 * 1024:
        return f"{n / 1048576:.1f} MB".replace(".", ",")
    return f"{max(1, round(n / 1024))} KB"


def fmt_date(iso):
    """'2026-12-17T09:00:00Z' → '17/12/2026'."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


def detail_rows(kind, developer_name, version, arch="", size=0, date="", bundle=""):
    """Các hàng 'Thông tin chi tiết' — cùng nhãn, cùng thứ tự cho dylib / deb / ipa."""
    rows = [
        ("Loại tệp", file_type(kind, arch)),
        ("Nhà phát triển", developer_name),
        ("Phiên bản", clean_version(version)),
        ("Kiến trúc", arch if kind != "ipa" else ""),
        ("Kích cỡ", fmt_size(size)),
        ("Phát hành", fmt_date(date)),
        ("Định danh", bundle),
    ]
    return [(k, str(v)) for k, v in rows if v]
