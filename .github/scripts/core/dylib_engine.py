# .github/scripts/core/dylib_engine.py
import os
import sys
import json
import logging
import hashlib
import re
import datetime
from urllib.parse import urlparse
import config

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from . import utils
from . import describe
from collections import defaultdict

logger = logging.getLogger(__name__)


def clean_string_for_match(text):
    if not text:
        return ""
    return re.sub(r'[^a-z0-9]', '', text.lower())


def _iso8601_z(dt):
    """
    🔑 FIX QUAN TRỌNG: Định dạng ISO8601 chuẩn 'Z' (không micro-giây).
    Python's `datetime.isoformat()` mặc định trả về dạng '+00:00' kèm
    micro-giây (vd: 2026-06-21T12:34:56.789012+00:00) — Swift's mặc định
    ISO8601DateFormatter (mà Feather/AltStore dùng để decode versionDate)
    KHÔNG parse được dạng này, chỉ chấp nhận đúng hậu tố 'Z' không phần
    thập phân (vd: 2026-06-21T12:34:56Z). Đây là nguyên nhân chính khiến
    Feather báo "không thể đọc dữ liệu vì định dạng không đúng".
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    dt = dt.astimezone(datetime.timezone.utc)
    return dt.strftime('%Y-%m-%dT%H:%M:%SZ')


def _now_iso8601_z():
    return _iso8601_z(datetime.datetime.now(datetime.timezone.utc))


def _file_mtime_iso8601_z(path):
    """Lấy ngày sửa đổi cuối của tệp .dylib cục bộ làm 'versionDate'."""
    try:
        ts = os.path.getmtime(path)
        return _iso8601_z(datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc))
    except Exception:
        return _now_iso8601_z()


def _arch_rank(arch):
    """Thứ tự ưu tiên kiến trúc khi xếp 'bản mới nhất' đại diện cho app
    (top-level name/icon/version...) — arm64e/arm64 phổ biến trên thiết
    bị đời mới nên ưu tiên hiển thị trước, nhưng KHÔNG dùng để loại bỏ
    kiến trúc nào, vì mỗi kiến trúc vẫn giữ 1 entry riêng trong versions[]."""
    a = (arch or "").lower()
    if "arm64e" in a:
        return 0
    if "arm64" in a:
        return 1
    if "arm" in a:
        return 2
    return 3


def _arch_suffix(arch):
    """
    🔑 Rút gọn chuỗi kiến trúc đầy đủ (vd 'iphoneos-arm64e') thành hậu
    tố ngắn gọn (vd 'arm64e') để gắn vào chuỗi version — biến mỗi cặp
    (version, kiến trúc) thành 1 'version' RIÊNG BIỆT trong Feather:
        com.w3ltyyy.lead_1.3.1_iphoneos-arm.dylib    -> "1.3.1-arm"
        com.w3ltyyy.lead_1.3.1_iphoneos-arm64.dylib  -> "1.3.1-arm64"
        com.w3ltyyy.lead_1.3.1_iphoneos-arm64e.dylib -> "1.3.1-arm64e"
    => Không cần "chọn 1 bản đại diện rồi bỏ các bản còn lại" như trước —
    GOM ĐỦ cả 3 kiến trúc, không mất dữ liệu nào.
    """
    a = (arch or "").strip()
    if not a:
        return "arm"
    suffix = a.split('-')[-1] if '-' in a else a
    return suffix.lower() or "arm"


def _composite_version(ver, arch):
    """Ghép version + hậu tố kiến trúc, vd '1.3.1' + 'iphoneos-arm' -> '1.3.1-arm'."""
    return f"{ver}-{_arch_suffix(arch)}"


def calculate_hashes_from_local(path):
    """Tính hash chuẩn cho file .dylib cục bộ (streaming tránh tràn RAM)"""
    md5 = hashlib.md5()
    sha1 = hashlib.sha1()
    sha256 = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                md5.update(chunk)
                sha1.update(chunk)
                sha256.update(chunk)
    except Exception as e:
        logger.error(f"⚠️ Lỗi tính hash dylib [{path}]: {e}")
        return "0" * 32, "0" * 40, "0" * 64
    return md5.hexdigest(), sha1.hexdigest(), sha256.hexdigest()


def parse_dylib_filename(filename):
    """
    Phân tách tên file .dylib để lấy các trường nhận diện:
    Ví dụ: com.kyic.glow_1.3.1_iphoneos-arm.dylib
    -> id_or_name: com.kyic.glow, ver: 1.3.1, arch: iphoneos-arm
    """
    name_no_ext = filename.rsplit('.', 1)[0]
    parts = name_no_ext.split('_')

    id_or_name = parts[0] if len(parts) > 0 else name_no_ext
    ver = parts[1] if len(parts) > 1 else None
    arch = parts[2] if len(parts) > 2 else None

    return id_or_name, ver, arch


def resolve_display_name(deb_match, fallback_id):
    """
    FIX: Suy ra "tên đẹp" cho dylib, đồng bộ logic với sileo_engine.py.

    Thứ tự ưu tiên:
    1. Field 'Name' từ deb_match (dữ liệu DEB đã đối chiếu được) — nếu
       hợp lệ và KHÔNG phải là bundle ID trá hình (Name == Package).
    2. Fallback: lấy đoạn cuối cùng của bundle ID/tên file dylib
       (com.w3ltyyy.lead → lead → Lead), viết hoa chữ cái đầu.
    """
    def _looks_like_bundle_id(s):
        return bool(re.match(r'^[a-z0-9]+(\.[a-z0-9]+){2,}$', s.strip()))

    name = (deb_match or {}).get("Name", "")
    name = name.strip() if isinstance(name, str) else ""

    if name and not _looks_like_bundle_id(name):
        return name

    base = fallback_id.strip().split('.')[-1] if fallback_id else fallback_id
    base = base or fallback_id or "tweak"
    return base[:1].upper() + base[1:] if base else base


def _extract_deb_filename(dict_key):
    """
    Lấy tên tệp .deb gốc từ 1 record trong system_db["tweaks"].

    ĐỐI CHIẾU THỰC TẾ với sileo_engine.py: `system_db["tweaks"][f_url] =
    deb_info` — value (deb_info) chỉ là control data thuần (Package/Name/
    Version/Architecture/Description/...), KHÔNG có field "Filename" nào.
    Tên tệp .deb thật ra nằm ở chính KEY của dict (f_url): với .deb cloud,
    f_url = asset["url"] (link release asset, có thể kèm query string
    token); với .deb local, f_url = BASE_URL + relative_path (kết thúc
    bằng đúng tên tệp). Nên lấy basename từ phần path của key, bỏ qua
    query string (?...) nếu có.
    """
    if not dict_key:
        return ""
    path_part = urlparse(str(dict_key)).path or str(dict_key)
    return os.path.basename(path_part)


def find_matching_deb_data(f_name, system_db):
    """
    🔑 CHÌA KHÓA ĐỐI CHIẾU: tên tệp .dylib và tên tệp .deb tương ứng về cơ
    bản GIỐNG HOÀN TOÀN, chỉ khác phần đuôi mở rộng. Ví dụ:
        com.kyic.glow_1.3.1_iphoneos-arm.deb
        com.kyic.glow_1.3.1_iphoneos-arm.dylib
    => Chỉ cần so khớp toàn bộ tên tệp (bỏ đuôi, đã chuẩn hoá) là đủ
    xác định chính xác gói .deb tương ứng.

    FIX (bỏ fallback fuzzy match): trước đây nếu không khớp tuyệt đối tên
    tệp, hàm rơi xuống _fallback_fuzzy_match_deb() — so khớp lỏng theo
    "đoạn cuối cùng" của Package ID hoặc Name. Điều kiện này quá lỏng:
    một dylib tên ngắn/generic (vd "mod", "lead") có thể trùng tình cờ với
    đoạn cuối Package/Name của MỘT TWEAK KHÔNG LIÊN QUAN, khiến dylib bị
    gán nhầm toàn bộ Description/Author/Icon của tweak đó. Vì description
    sai này còn bị ghi cứng vào file v{version}.txt (xem vòng lặp chính),
    lỗi tồn tại vĩnh viễn qua các lần chạy sau, dù chạy lại nhiều lần.
    -> Bỏ hẳn fuzzy match. Nếu không khớp tuyệt đối tên tệp, trả về None
    (không có deb_match) — dylib sẽ dùng mô tả mặc định an toàn, chấp
    nhận giảm tỷ lệ khớp được để loại bỏ rủi ro gán nhầm dữ liệu.
    """
    dylib_base = clean_string_for_match(f_name.rsplit('.', 1)[0])
    tweaks_dict = system_db.get("tweaks", {})

    for key, deb_info in tweaks_dict.items():
        deb_filename = _extract_deb_filename(key)
        deb_base = clean_string_for_match(os.path.splitext(deb_filename)[0])
        if deb_base and deb_base == dylib_base:
            return deb_info

    return None


def _version_note(dylib_name, version):
    """Ghi chú ĐÚNG của phiên bản (v{ver}.txt). Không có thì rỗng (không rơi về mô tả sản phẩm)."""
    try:
        with open(os.path.join(config.DYLIB_DESC_DIR, dylib_name, f"v{version}.txt"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _clean_product_desc(dylib_name, version, deb_match):
    """Mô tả SẢN PHẨM (không lẫn khối 'Cập nhật tự động'/ghi chú phát hành): control Description > default.txt > mặc định."""
    cand = [(deb_match or {}).get("Description")]
    df = os.path.join(config.DYLIB_DESC_DIR, dylib_name, "default.txt")
    try:
        with open(df, encoding="utf-8") as f:
            cand.append(f.read())
    except OSError:
        pass
    for c in cand:
        t = describe.product_text(c)
        if t and len(t.strip()) > 5:
            return t.strip()
    return f"Tinh chỉnh {dylib_name} từ Kyic storage."


def get_dylib_assets(dylib_name, deb_match, bundle=None):
    """
    FIX MỚI: Lấy đầy đủ asset (icon/banner/screenshots) cho dylib —
    cùng tinh thần get_tweak_assets() của sileo_engine.py, vì dylib
    sideload độc lập qua TrollFools/SideStore cần hiển thị đẹp trên
    web giống Feather, không chỉ icon đơn thuần.

    Thứ tự ưu tiên:
    1. Control field khai báo trong deb_match (Icon/Banner/Screenshots)
       nếu dylib đối chiếu khớp được với 1 gói .deb đã xử lý trước đó.
    2. Quét thư mục local đã tải/upload sẵn:
       repo/data/icons/<base>.*  và  repo/data/images/<dylib_name>/*
    3. Asset mặc định của repo (SOURCE_LOGO / DEFAULT_BANNER / default screens).
    """
    exts = ['.png', '.jpg', '.jpeg', '.webp']
    base_variant = clean_string_for_match(dylib_name) or "default"

    def build_icon_url(file_name):
        return f"{config.RAW_URL.rstrip('/')}/{config.ICON_DIR_NAME.strip('/')}/{file_name}"

    def build_image_url(file_name):
        return f"{config.RAW_URL.rstrip('/')}/{config.IMG_DIR_NAME.strip('/')}/{img_folder}/{file_name}"

    local_icons = os.listdir(config.ICON_DIR) if os.path.exists(config.ICON_DIR) else []
    pkg_id = bundle or (deb_match.get('Package') if deb_match else None)
    img_folder = utils.resolve_asset_dir_multi(config.IMG_DIR, utils.asset_names(dylib_name, pkg_id))
    dylib_img_dir = os.path.join(config.IMG_DIR, img_folder)
    local_images = os.listdir(dylib_img_dir) if os.path.exists(dylib_img_dir) else []

    icon_url, banner_url, video_url, screens = None, None, None, []

    if deb_match:
        remote_icon = deb_match.get('Icon') or deb_match.get('icon')
        if remote_icon and str(remote_icon).startswith("http"):
            if utils.download_resource_to_local(remote_icon, os.path.join(config.ICON_DIR, f"{base_variant}.jpg")):
                icon_url = build_icon_url(f"{base_variant}.jpg")

        remote_banner = deb_match.get('Banner') or deb_match.get('banner')
        if remote_banner and str(remote_banner).startswith("http"):
            os.makedirs(dylib_img_dir, exist_ok=True)
            if utils.download_resource_to_local(remote_banner, os.path.join(dylib_img_dir, f"{base_variant}_banner.jpg")):
                banner_url = build_image_url(f"{base_variant}_banner.jpg")

        remote_video = deb_match.get('Video') or deb_match.get('video')
        if remote_video and str(remote_video).startswith("http"):
            os.makedirs(dylib_img_dir, exist_ok=True)
            if utils.download_resource_to_local(remote_video, os.path.join(dylib_img_dir, f"{base_variant}.mp4")):
                video_url = build_image_url(f"{base_variant}.mp4")

        raw_screens_data = (
            deb_match.get('Screenshots') or deb_match.get('screenshots')
            or deb_match.get('Screenshot') or deb_match.get('screenshot')
        )
        if raw_screens_data:
            urls_list = utils.split_urls(raw_screens_data)

            os.makedirs(dylib_img_dir, exist_ok=True)
            for idx, scr_url in enumerate(urls_list, start=1):
                if str(scr_url).startswith("http"):
                    if utils.download_resource_to_local(scr_url, os.path.join(dylib_img_dir, f"{base_variant}_{idx}.jpg")):
                        screens.append(build_image_url(f"{base_variant}_{idx}.jpg"))

    # ── Fallback: tìm trong thư mục local đã tải/upload sẵn ──
    if not icon_url:
        matched = next(
            (f for f in local_icons
             if clean_string_for_match(f.rsplit('.', 1)[0]) == base_variant
             and any(f.lower().endswith(e) for e in exts)),
            None
        )
        if matched:
            icon_url = build_icon_url(matched)

    if not banner_url:
        matched = next(
            (f for f in local_images
             if clean_string_for_match(f.rsplit('.', 1)[0]) in [f"{base_variant}banner", f"{base_variant}_banner"]
             and any(f.lower().endswith(e) for e in exts)),
            None
        )
        if matched:
            banner_url = build_image_url(matched)

    if not video_url:
        matched = next(
            (f for f in local_images if clean_string_for_match(f) == f"{base_variant}.mp4"),
            None
        )
        if matched:
            video_url = build_image_url(matched)

    if not screens:
        for i in range(1, 16):
            matched = next(
                (f for f in local_images
                 if clean_string_for_match(f.rsplit('.', 1)[0]) in [f"{base_variant}_{i}", f"{base_variant}{i}"]
                 and any(f.lower().endswith(e) for e in exts)),
                None
            )
            if matched:
                screens.append(build_image_url(matched))

    # Không đặt tên đúng chuẩn vẫn nhận: quét cả thư mục ảnh của dylib
    if not (banner_url and video_url and screens) and local_images:
        found = utils.scan_local_images(dylib_img_dir)
        if not banner_url and found["banner"]: banner_url = build_image_url(found["banner"])
        if not video_url and found["video"]: video_url = build_image_url(found["video"])
        if not screens: screens = [build_image_url(f) for f in found["screens"]]

    if not icon_url:
        icon_url = config.SOURCE_LOGO
    if not banner_url:
        banner_url = config.DEFAULT_BANNER
    if not video_url:
        video_url = config.DEFAULT_VIDEO
    if not screens:
        screens = utils.get_default_screens()

    return {
        "icon": utils.clean_github_url(icon_url),
        "banner": utils.clean_github_url(banner_url),
        "video": utils.clean_github_url(video_url),
        "screenshots": [utils.clean_github_url(s) for s in screens if s]
    }


def build_dylib_depiction_json(safe_filename, dylib_name, version, description, assets, author, bundle, architecture, extra):
    """
    FIX MỚI: Depiction JSON riêng từng version+arch cho dylib — KHÔNG
    dùng format DepictionTabView của Sileo (dylib không qua APT/Sileo),
    mà dùng cấu trúc key-value đơn giản giống phong cách Feather, để
    dylib.html trên web tự đọc và hiển thị trực tiếp.

    Cấu trúc: repo/data/desc/dylibs/<DylibName>/<safe_filename>.json
    """
    author = describe.developer(author, config.REPO_NAME)
    final_description = description   # luôn là mô tả SẢN PHẨM (ghi chú phiên bản nằm ở "changelog")
    changelog_markdown = config.get_dylib_changelog_history(dylib_name, version)

    target_folder, json_filename = config.get_dylib_depiction_path(dylib_name, safe_filename)
    os.makedirs(target_folder, exist_ok=True)
    file_path = os.path.join(target_folder, json_filename)

    clean_desc = utils.smart_truncate_description(final_description, max_chars=1000)

    depiction_data = {
        "name": str(dylib_name),
        "bundle": str(bundle),
        "version": describe.clean_version(version),
        "architecture": str(architecture),
        "author": str(author),
        "fileType": describe.file_type("dylib", architecture),
        "details": [{"label": k, "value": v} for k, v in describe.detail_rows(
            "dylib", author, version, architecture, extra.get("size", 0), extra.get("date"), bundle)],
        "description": clean_desc,
        "changelog": changelog_markdown,
        "icon": assets["icon"],
        "banner": assets["banner"],
        "video": assets.get("video"),
        "screenshots": assets["screenshots"],
        "size": extra.get("size", 0),
        "md5": extra.get("md5", ""),
        "sha1": extra.get("sha1", ""),
        "sha256": extra.get("sha256", ""),
        "downloadURL": extra.get("downloadURL", ""),
        "versionDate": extra.get("date") or _now_iso8601_z(),
        "generated_at": _now_iso8601_z()
    }

    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(depiction_data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"❌ Lỗi ghi depiction JSON cho dylib {safe_filename}: {e}")
        return None

    # FIX: URL public trỏ tới file depiction vừa ghi — dùng cho field
    # "depictionURL" trong dylibs.json để web fetch chi tiết từng bản.
    rel = os.path.relpath(file_path, config.REPO_OUTPUT_DIR).replace("\\", "/")
    return f"{config.BASE_URL.rstrip('/')}/{rel.lstrip('/')}"


def run_dylib_engine(release_assets, dylib_db, system_db):
    """
    🌟 PHÂN HỆ XỬ LÝ DYLIBS (kiến trúc Feather + nội dung kiểu Sileo):

    - Quét .dylib cục bộ (repo/dylibs/).
    - Đối chiếu với system_db["tweaks"] (do sileo_engine xử lý trước đó
      trong main.py) để lấy Name/Author/Icon/Description đẹp — giống deb.
    - Gom theo bundle để xuất "versions[]" như apps.json của Feather.
    - Mỗi version+arch có file changelog .txt riêng + depiction .json
      riêng tại repo/data/desc/dylibs/<Name>/ — không version nào đè
      version khác.

    🔑 FIX QUAN TRỌNG: dylib_db là dict cache riêng của dylib (giống
    feather_db/sileo_db ở main.py), được MUTATE TRỰC TIẾP
    (dylib_db["dylibs"][key] = ...) — giống hệt pattern feather_engine.py
    ghi feather_db["apps"][...] và sileo_engine.py ghi system_db["tweaks"][...].
    KHÔNG tự ghi file wikidylibs.json ở đây nữa — main.py sẽ gọi
    data.save_databases() SAU KHI hàm này chạy xong để ghi ra file thật.
    (Bug cũ: hàm này tạo dict cục bộ + tự ghi file ngay, rồi
    save_databases() ở main.py ghi đè lại bằng dylib_db rỗng chưa cập nhật
    → wikidylibs.json luôn thành {"dylibs": {}}.)
    """
    logger.info("🚀 Khởi chạy phân hệ xử lý dữ liệu dylibs chuyên sâu...")

    processed_dylibs_titles = []
    dylib_db.setdefault("dylibs", {})
    wiki_dylibs_data = dylib_db["dylibs"]   # ← THAM CHIẾU trực tiếp (không copy!)
    dylibs_map = defaultdict(list)  # group theo bundle để dựng versions[]

    processed_safenames = set()

    # ── CLOUD .dylib (GitHub Release) ─────────────────────────────────
    # Schema giống sileo_engine.py dòng 438-441:
    #   asset["name"]  → tên file (bundle_ver_arch.dylib)
    #   asset["url"]   → downloadURL thật, KHÔNG tải về lưu local
    #   asset["size"]  → kích thước bytes
    #   asset["date"]  → versionDate thật từ GitHub (ISO 8601)
    #   asset["body"]  → release note → lưu v{ver}.txt → localizedDescription
    # Hash: tải tạm vào tempfile → tính MD5/SHA256 → xoá ngay (mirror
    # calculate_hashes_from_url của sileo_engine, không nhân đôi dung lượng).
    for asset in (release_assets if isinstance(release_assets, list) else []):
        f_name    = asset.get("name", "")
        f_url     = asset.get("url", "")
        file_size = int(asset.get("size", 0))
        if not f_name.endswith(".dylib") or not f_url:
            continue

        safe_filename = f_name.rsplit('.', 1)[0]
        if safe_filename in processed_safenames:
            continue
        processed_safenames.add(safe_filename)

        id_or_name, dylib_ver, dylib_arch = parse_dylib_filename(f_name)
        deb_match   = find_matching_deb_data(f_name, system_db)
        dylib_name  = resolve_display_name(deb_match, id_or_name)
        version     = dylib_ver or (deb_match.get("Version") if deb_match else "1.0")
        architecture = dylib_arch or (deb_match.get("Architecture") if deb_match else "iphoneos-arm")
        bundle      = (deb_match.get("Package") if deb_match else None) or (
            id_or_name if '.' in id_or_name else f"com.kyic.{id_or_name.lower()}"
        )
        author      = describe.developer(deb_match.get("Author") if deb_match else None, config.REPO_NAME)
        section     = (deb_match.get("Section") if deb_match else None) or "Tweaks"
        permissions = utils.format_permissions(deb_match.get("Permissions", {})) if deb_match else {}

        # versionDate lấy từ asset["date"] (ngày phát hành thật trên GitHub)
        version_date = _iso8601_z(
            datetime.datetime.fromisoformat(
                asset["date"].replace("Z", "+00:00")
            )
        ) if asset.get("date") else _now_iso8601_z()

        logger.info(f"-> Đang quét Cloud Dylib: {dylib_name} [{architecture}/v{version}]")
        processed_dylibs_titles.append(dylib_name)

        # Tải tạm để tính hash, xoá ngay — downloadURL giữ nguyên f_url
        md5, sha1, sha256 = "0"*32, "0"*40, "0"*64
        try:
            import urllib.request, tempfile
            req = urllib.request.Request(f_url, headers={"User-Agent": "Mozilla/5.0"})
            with tempfile.NamedTemporaryFile(suffix=".dylib", delete=False) as tmp:
                tmp_path = tmp.name
                md5h = __import__("hashlib").md5()
                sha1h = __import__("hashlib").sha1()
                sha256h = __import__("hashlib").sha256()
                with urllib.request.urlopen(req, timeout=60) as resp:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk: break
                        tmp.write(chunk); md5h.update(chunk); sha1h.update(chunk); sha256h.update(chunk)
            os.remove(tmp_path)
            md5, sha1, sha256 = md5h.hexdigest(), sha1h.hexdigest(), sha256h.hexdigest()
        except Exception as e:
            logger.warning(f"⚠️ Không tính được hash cloud dylib [{f_name}]: {e}")

        # ── Tách biệt 2 loại nội dung ──────────────────────────────────
        # product_description : mô tả chính về sản phẩm (từ deb_match.Description
        #   hoặc default.txt). Dùng cho top-level localizedDescription.
        # version_changelog   : ghi chú phiên bản (từ asset["body"] = Release Note).
        #   Lưu v{ver}.txt → dùng cho từng entry trong versions[].
        product_description = _clean_product_desc(dylib_name, version, deb_match)

        release_note = asset.get("body", "").strip()
        if release_note and len(release_note) > 10:
            dylib_desc_dir = os.path.join(config.DYLIB_DESC_DIR, dylib_name)
            version_file   = os.path.join(dylib_desc_dir, f"v{version}.txt")
            if not os.path.exists(version_file):
                os.makedirs(dylib_desc_dir, exist_ok=True)
                try:
                    with open(version_file, 'w', encoding='utf-8') as vf:
                        vf.write(release_note)
                    logger.info(f"💾 Lưu changelog cloud dylib: {version_file}")
                except Exception as e:
                    logger.warning(f"⚠️ Không lưu changelog {dylib_name} v{version}: {e}")

        # raw_description dùng trong depiction JSON — ưu tiên release_note
        # (nội dung mới nhất), fallback về product_description
        raw_description = product_description
        assets = get_dylib_assets(dylib_name, deb_match, bundle)
        depiction_url = build_dylib_depiction_json(
            safe_filename, dylib_name, version, raw_description, assets,
            author, bundle, architecture,
            extra={"size": file_size, "md5": md5, "sha1": sha1, "sha256": sha256,
                   "downloadURL": f_url, "date": version_date}
        )

        wiki_dylibs_data[f_url] = {
            "Package": bundle, "Name": dylib_name, "Version": version,
            "Architecture": architecture, "Section": section, "Author": author,
            "Description": product_description, "Icon": assets.get("icon", ""), 
            "Banner": assets.get("banner", ""),
            "Video": assets.get("video"), "Screenshots": assets.get("screenshots", []),
            "Size": file_size, "MD5": md5, "SHA1": sha1, "SHA256": sha256,
            "Dylib_File": f_name, "VersionDate": version_date,
            "Permissions": permissions, "is_cloud": True
        }
        # Tránh trùng (ver, arch) nếu cùng bundle xuất hiện nhiều lần
        existing_keys = {(e["ver"], e["architecture"]) for e in dylibs_map[bundle]}
        if (str(version), architecture) not in existing_keys:
            dylibs_map[bundle].append({
                "name": dylib_name, "ver": str(version), "bundle": bundle,
                "architecture": architecture, "size": file_size,
                "downloadURL": f_url, "md5": md5, "sha1": sha1, "sha256": sha256,
                "author": author, "icon": assets.get("icon", ""), "banner": assets.get("banner", ""),
                "video": assets.get("video"), "screenshots": assets.get("screenshots", []),
                "depictionURL": depiction_url, "date": version_date, "permissions": permissions,
                "safe_file": safe_filename,
                "product_description": product_description,
                "version_changelog": _version_note(dylib_name, version)
            })

    # ── LOCAL .dylib (repo/dylibs/ + subfolder) ────────────────────────────────────
    dylibs_input_dir = getattr(config, "DYLIBS_INPUT_DIR", os.path.join(config.REPO_OUTPUT_DIR, "dylibs"))
    os.makedirs(dylibs_input_dir, exist_ok=True)
    
    # ✅ FIX: Recursively walk subfolder (os.walk thay vì os.listdir)
    dylib_files = []
    for root, dirs, files in os.walk(dylibs_input_dir):
        for file in sorted(files):
            if file.endswith('.dylib') and not file.startswith('.'):
                full_path = os.path.join(root, file)
                dylib_files.append((file, full_path))  # (filename, full_path)
    
    logger.info(f"📂 Quét thư mục local dylib: {dylibs_input_dir}")
    logger.info(f"📦 Tìm thấy {len(dylib_files)} tệp .dylib cục bộ (recursive)")
    
    if not dylib_files:
        logger.warning(f"⚠️ Thư mục {dylibs_input_dir} RỖNG hoặc không có file .dylib")
        logger.info(f"   💡 Để scan local dylibs, thêm .dylib files vào folder này")
        logger.info(f"   💡 Format file: {{bundle}}_{{version}}_{{architecture}}.dylib")
        logger.info(f"      Ví dụ: com.kyic.glow_1.3.1_iphoneos-arm64.dylib")
    else:
        logger.info(f"   📋 File tìm thấy:")
        for fname, fpath in dylib_files:
            rel_path = os.path.relpath(fpath, dylibs_input_dir)
            logger.info(f"      • {rel_path}")

    for f_name, path in dylib_files:
        if f_name.rsplit('.', 1)[0] in processed_safenames:
            continue
        # ✅ path đã có từ os.walk(), không cần tạo lại!
        safe_filename = f_name.rsplit('.', 1)[0]
        id_or_name, dylib_ver, dylib_arch = parse_dylib_filename(f_name)
        
        # ⚠️ Kiểm tra format filename
        if not dylib_ver or not dylib_arch:
            logger.warning(f"⚠️ File {f_name} không đúng format!")
            logger.info(f"   💡 Nên rename thành: {{bundle}}_{{version}}_{{architecture}}.dylib")
            logger.info(f"      Ví dụ: com.kyic.autocat_1.3.1_iphoneos-arm64.dylib")
            logger.info(f"   💡 File sẽ được xử lý với version=1.0, arch=iphoneos-arm64 (mặc định)")

        # 1. Đối chiếu để lấy thông tin đẹp từ DEB đã xử lý trước đó (nếu có)
        deb_match = find_matching_deb_data(f_name, system_db)

        md5, sha1, sha256 = calculate_hashes_from_local(path)
        file_size = int(os.path.getsize(path))
        relative_path = os.path.relpath(path, config.REPO_OUTPUT_DIR).replace("\\", "/")
        download_url = f"{config.BASE_URL.rstrip('/')}/{relative_path.lstrip('/')}"
        version_date = _file_mtime_iso8601_z(path)
        permissions = utils.format_permissions(deb_match.get('Permissions', {})) if deb_match else {}

        # FIX: tên đẹp — ưu tiên Name từ deb_match, fallback đoạn cuối bundle ID
        dylib_name = resolve_display_name(deb_match, id_or_name)

        version = dylib_ver if dylib_ver else (deb_match.get("Version") if deb_match else "1.0")
        architecture = dylib_arch if dylib_arch else (deb_match.get("Architecture") if deb_match else "iphoneos-arm64")
        bundle = deb_match.get("Package", id_or_name) if deb_match else (
            id_or_name if '.' in id_or_name else f"com.kyic.{id_or_name.lower()}"
        )
        author = describe.developer(deb_match.get("Author") if deb_match else None, config.REPO_NAME)
        section = deb_match.get("Section", "Tweaks") if deb_match else "Tweaks"
        # FIX: Tách rõ "mô tả sản phẩm" và "changelog phiên bản"
        # product_description: mô tả chính về sản phẩm — từ deb_match.Description
        #   (nếu có và không phải chuỗi generic), hoặc đọc default.txt.
        #   KHÔNG ghi vào v{ver}.txt (tránh trộn lẫn với release note).
        # version_changelog  : lịch sử thay đổi — đọc từ v{ver}.txt đã lưu
        #   trước (có thể từ lần build trước khi còn cloud asset), hoặc
        #   fallback về product_description nếu chưa có file .txt nào.
        real_description = deb_match.get("Description") if deb_match else None
        product_description = _clean_product_desc(dylib_name, version, deb_match)
        _, _desc_note = describe.split_product_note(real_description or "")

        # CHỈ lưu v{ver}.txt khi có Description THẬT từ deb_match và file
        # chưa tồn tại — không ghi chuỗi mặc định generic (tránh "đóng băng")
        if _desc_note and len(_desc_note.strip()) > 10:
            dylib_desc_dir = os.path.join(config.DYLIB_DESC_DIR, dylib_name)
            version_file = os.path.join(dylib_desc_dir, f"v{version}.txt")
            if not os.path.exists(version_file):
                os.makedirs(dylib_desc_dir, exist_ok=True)
                try:
                    with open(version_file, 'w', encoding='utf-8') as f:
                        f.write(_desc_note.strip())
                    logger.info(f"💾 Lưu changelog dylib: {version_file}")
                except Exception as e:
                    logger.warning(f"⚠️ Không lưu changelog cho dylib {dylib_name} v{version}: {e}")

        logger.info(f"-> Đang quét Dylib: {dylib_name} [{architecture}/v{version}]")
        processed_dylibs_titles.append(dylib_name)

        # 3. FIX MỚI: Đầy đủ asset (icon/banner/screenshots) — cần cho
        # sideload qua TrollFools/SideStore hiển thị đẹp trên web.
        assets = get_dylib_assets(dylib_name, deb_match, bundle)

        # 4. FIX MỚI: Depiction JSON riêng từng version+arch
        depiction_url = build_dylib_depiction_json(
            safe_filename, dylib_name, version, product_description, assets, author, bundle, architecture,
            extra={"size": file_size, "md5": md5, "sha1": sha1, "sha256": sha256, "downloadURL": download_url, "date": version_date}
        )

        # 5. Cache thô đầy đủ thuộc tính — giữ wikidylibs.json để tránh
        # tính lại hash mỗi lần chạy (như cơ chế cache của feather/sileo).
        # Đây là cache NỘI BỘ, không phải file Feather đọc trực tiếp, nên
        # vẫn giữ đầy đủ field thô (Architecture/Banner/Video/Permissions...)
        # dù dylibs.json public ra ngoài đã lược bớt theo chuẩn apps.json.
        wiki_dylibs_data[download_url] = {
            "Package": bundle, "Name": dylib_name, "Version": version,
            "Architecture": architecture, "Section": section, "Author": author,
            "Description": product_description, "Icon": assets.get("icon", ""), 
            "Banner": assets.get("banner", ""),
            "Video": assets.get("video"), "Screenshots": assets.get("screenshots", []), 
            "Size": file_size,
            "MD5": md5, "SHA1": sha1, "SHA256": sha256, "Dylib_File": f_name,
            "VersionDate": version_date, "Permissions": permissions
        }

        # Tránh trùng (ver, arch) nếu cùng bundle xuất hiện cả cloud lẫn local
        existing_keys = {(e["ver"], e["architecture"]) for e in dylibs_map[bundle]}
        if (str(version), architecture) in existing_keys:
            logger.info(f"⏭️  Bỏ qua trùng local dylib {bundle} v{version} [{architecture}]")
            continue

        dylibs_map[bundle].append({
            "name": dylib_name, "ver": str(version), "bundle": bundle,
            "architecture": architecture, "size": file_size,
            "downloadURL": download_url, "md5": md5, "sha1": sha1, "sha256": sha256,
            "author": author, "icon": assets.get("icon", ""), "banner": assets.get("banner", ""),
            "video": assets.get("video"), "screenshots": assets.get("screenshots", []),
            "depictionURL": depiction_url, "date": version_date, "permissions": permissions,
            "safe_file": safe_filename,
            "product_description": product_description,
            "version_changelog": _version_note(dylib_name, version)
        })

    # 6. FIX MỚI: Chuẩn hoá output theo ĐÚNG cấu trúc Feather apps.json —
    # root: name/identifier/iconURL/apps/news; mỗi app: name/
    # bundleIdentifier/developerName/subtitle/localizedDescription/
    # iconURL/tintColor/version/versionDate/size/downloadURL/versions[]/
    # screenshotURLs/videoURL/appPermissions. KHÔNG kèm field lạ
    # (architecture/depictionURL/bannerURL) — field lạ + ngày sai chuẩn
    # ISO8601 ('+00:00' thay vì 'Z') là nguyên nhân Feather báo lỗi
    # "không thể đọc dữ liệu vì định dạng không đúng".
    # Lưu ý kiến trúc: dylib có 3 bản arm/arm64/arm64e cùng version số —
    # thay vì chọn 1 bản đại diện rồi bỏ phí các bản còn lại, ta NHÚNG
    # kiến trúc vào chuỗi "version" (vd "1.3.1-arm", "1.3.1-arm64",
    # "1.3.1-arm64e") để mỗi kiến trúc trở thành 1 entry RIÊNG trong
    # versions[] — Feather vẫn đọc tốt vì "version" chỉ là chuỗi tự do,
    # không validate theo semver. Không mất dữ liệu kiến trúc nào.
    final_dylibs = []
    for bundle, versions in dylibs_map.items():
        # Sắp xếp: version số mới nhất trước; cùng version số thì kiến
        # trúc tốt nhất (arm64e > arm64 > arm) lên trước — chỉ ảnh hưởng
        # thứ tự hiển thị, KHÔNG loại bỏ bản nào.
        sorted_versions = sorted(
            versions,
            key=lambda v: (utils.parse_version_tuple(v['ver']), -_arch_rank(v['architecture'])),
            reverse=True
        )
        latest = sorted_versions[0]

        def _product_desc(v):
            """Mô tả sản phẩm (sạch, không kèm kiến trúc/ghi chú — kiến trúc nằm ở versions[].architecture)."""
            return describe.product_text(v['product_description']) or v['product_description']

        def _version_desc(v):
            """'Có gì mới' của từng entry trong versions[]: danh sách thay đổi thật + vài dòng thông tin ngắn."""
            return describe.tidy_note(v['version_changelog'], v['name'], v['ver'])

        # Cùng 1 số phiên bản có nhiều kiến trúc → mới cần hậu tố để phân biệt; 1 kiến trúc → giữ số phiên bản sạch.
        _per_ver = defaultdict(int)
        for v in sorted_versions:
            _per_ver[v['ver']] += 1

        def _ver_label(v):
            return _composite_version(v['ver'], v['architecture']) if _per_ver[v['ver']] > 1 else describe.clean_version(v['ver'])

        final_dylibs.append({
            "name": latest['name'],
            "bundleIdentifier": bundle,
            "developerName": describe.developer(latest['author'], config.REPO_NAME),
            "subtitle": describe.file_type("dylib", latest['architecture']),
            "fileType": describe.file_type("dylib", latest['architecture']),
            "localizedDescription": _product_desc(latest),
            "iconURL": latest['icon'],
            "tintColor": config.TINT_COLOR,
            "version": _ver_label(latest),
            "versionDate": latest['date'],
            "size": latest['size'],
            "downloadURL": latest['downloadURL'],
            "versions": [
                {
                    "version": _ver_label(v),
                    "date": v['date'],
                    "size": v['size'],
                    "downloadURL": v['downloadURL'],
                    "localizedDescription": _version_desc(v),
                    "architecture": v['architecture'],
                    "md5": v.get('md5', ''),
                    "sha1": v.get('sha1', ''),
                    "sha256": v.get('sha256', '')
                }
                for v in sorted_versions
            ],
            "screenshotURLs": latest['screenshots'],
            "videoURL": latest['video'],
            "appPermissions": latest['permissions']
        })

    final_dylibs.sort(key=lambda x: x['name'].lower())

    gen_time = _now_iso8601_z()

    # 7. 🔑 FIX: KHÔNG tự ghi wikidylibs.json ở đây nữa!
    # wiki_dylibs_data đã là THAM CHIẾU trực tiếp tới dylib_db["dylibs"]
    # (gán ở đầu hàm), nên mọi entry thêm vào (dòng "wiki_dylibs_data[key] = ...")
    # đã tự động phản ánh vào dylib_db["dylibs"] — main.py sẽ gọi
    # data.save_databases(feather_db, sileo_db, dylib_db) SAU KHI hàm này
    # return để ghi ra file wikidylibs.json thật sự (đồng bộ với cách
    # feather_engine.py/sileo_engine.py hoạt động — KHÔNG tự ghi file
    # trong chính hàm engine).
    # Sắp xếp lại theo Name cho đẹp (không bắt buộc, nhưng giữ nhất quán
    # với thứ tự cũ của wiki_options_db_format).
    sorted_wiki = wiki_options_db_format(wiki_dylibs_data)
    dylib_db["dylibs"] = sorted_wiki
    dylib_db["generated_at"] = gen_time
    logger.info(f"💾 Cache wikidylibs (dylib_db['dylibs']) sẵn sàng: {len(sorted_wiki)} entries")
    logger.info(f"   (sẽ được ghi ra wikidylibs.json khi main.py gọi data.save_databases())")

    # 8. Xuất dylibs.json hoàn chỉnh ra repo root
    dylibs_output_path = os.path.join(config.REPO_OUTPUT_DIR, 'dylibs.json')
    output_json = {
        "name": config.REPO_NAME,
        "identifier": config.SOURCE_IDENTIFIER,
        "iconURL": config.SOURCE_LOGO,
        "apps": final_dylibs,
        "news": []
    }
    try:
        with open(dylibs_output_path, 'w', encoding='utf-8') as f:
            json.dump(output_json, f, indent=2, ensure_ascii=False)
        logger.info(f"✅ Đã kết xuất dylibs.json hoàn chỉnh: {dylibs_output_path}")
        logger.info(f"   📦 Tổng dylib: {len(final_dylibs)}")
        for app in final_dylibs:
            logger.info(f"      • {app['name']} ({app['bundleIdentifier']}) - {len(app.get('versions', []))} versions")
    except Exception as e:
        logger.error(f"❌ Lỗi ghi tệp dylibs.json: {e}")

    # Summary report
    logger.info("\n" + "=" * 70)
    logger.info("📊 DYLIB ENGINE SUMMARY")
    logger.info("=" * 70)
    logger.info(f"✅ Processed dylibs: {len(processed_dylibs_titles)}")
    logger.info(f"📦 Final dylibs.json apps: {len(final_dylibs)}")
    logger.info(f"💾 wikidylibs.json cache: {len(wiki_dylibs_data)} entries")
    logger.info("=" * 70 + "\n")

    return processed_dylibs_titles


def wiki_options_db_format(data_dict):
    """Hàm phụ trợ dọn dẹp hoặc sắp xếp lại dict giống wkidebs.json"""
    return {k: v for k, v in sorted(data_dict.items(), key=lambda item: item[1].get("Name", ""))}
