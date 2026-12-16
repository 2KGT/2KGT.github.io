# .github/scripts/core/media.py
# Chuẩn hoá ảnh/video upload vào repo/data/{images,icons} để Sileo/Cydia/Zebra/Feather/ESign… đọc được.
#
# QUY ƯỚC (chuẩn):
#   repo/data/icons/<Tên>.png|jpg                 icon (vuông, tối đa 512px)
#   repo/data/images/<Tên>/<Tên>_1.jpg … _N       ảnh chụp màn hình (đánh số liên tục)
#   repo/data/images/<Tên>/<Tên>_banner.jpg       banner
#   repo/data/images/<Tên>/<Tên>.mp4              video (H.264/AAC)
# NGUYÊN TẮC AN TOÀN: file đã chuẩn (đuôi .png/.jpg/.jpeg + nội dung đúng) KHÔNG đụng tới → link cũ không gãy.
# Chỉ xử lý: sai đuôi so với nội dung thật, định dạng lạ (webp/heic/gif/bmp/tiff/avif…), tên lộn xộn, quá lớn.
import os
import re
import shutil
import subprocess
import logging

import config

logger = logging.getLogger(__name__)

try:
    from PIL import Image, ImageOps
    try:  # HEIC/HEIF từ iPhone (nếu có pillow-heif)
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    HAS_PIL = True
except Exception:  # không có Pillow → bỏ qua, không làm hỏng pipeline
    HAS_PIL = False

OK_EXTS = (".png", ".jpg", ".jpeg")                       # định dạng mọi client đều đọc được
IMG_EXTS = OK_EXTS + (".webp", ".heic", ".heif", ".gif", ".bmp", ".tif", ".tiff", ".avif", ".jfif")
VID_EXTS = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
MAX_SIDE = 2000        # ảnh màn hình/banner: cạnh dài tối đa
ICON_SIZE = 512
REAL = {"PNG": ".png", "JPEG": ".jpg"}


def _natural(f):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', f)]


def _flatten(im):
    """Về RGB, nền trắng cho vùng trong suốt."""
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert("RGB")


def _real_format(path):
    try:
        with Image.open(path) as im:
            return im.format
    except Exception:
        return None


def _save_jpg(im, dst):
    im = ImageOps.exif_transpose(im)
    im = _flatten(im)
    if max(im.size) > MAX_SIDE:
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    im.save(dst, "JPEG", quality=90, optimize=True)


def _save_png_icon(im, dst):
    im = ImageOps.exif_transpose(im).convert("RGBA")
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))  # cắt vuông giữa
    if s > ICON_SIZE:
        im = im.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
    im.save(dst, "PNG", optimize=True)


def fix_in_place(path, kind="shot"):
    """
    Sửa 1 file ảnh vừa tải/upload: nội dung thật ≠ đuôi (vd webp lưu .jpg) → ghi lại đúng định dạng, GIỮ NGUYÊN tên.
    Trả về True nếu file dùng được. Không có Pillow → coi như dùng được (không sửa).
    """
    if not HAS_PIL or not os.path.isfile(path):
        return os.path.isfile(path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in OK_EXTS:
        return True
    fmt = _real_format(path)
    if fmt is None:
        logger.warning(f"⚠️ Không đọc được ảnh (hỏng?): {path}")
        return False
    want = ".png" if ext == ".png" else ".jpg"
    if REAL.get(fmt) == want:
        return True
    try:
        with Image.open(path) as im:
            im.load()
            tmp = path + ".tmp"
            (_save_png_icon if (want == ".png" and kind == "icon") else
             (lambda i, d: i.convert("RGBA").save(d, "PNG", optimize=True)) if want == ".png" else _save_jpg)(im, tmp)
        os.replace(tmp, path)
        logger.info(f"🔧 Sửa định dạng thật → {want[1:].upper()}: {os.path.basename(path)}")
        return True
    except Exception as e:
        logger.warning(f"⚠️ Không chuyển đổi được {path}: {e}")
        return False


def _convert(src, dst_base, kind):
    """Chuyển file lạ → .jpg (shot/banner) hoặc .png (icon). Trả về đường dẫn mới hoặc None."""
    try:
        with Image.open(src) as im:
            im.load()
            if kind == "icon":
                dst = dst_base + ".png"; _save_png_icon(im, dst)
            else:
                dst = dst_base + ".jpg"; _save_jpg(im, dst)
        return dst
    except Exception as e:
        logger.warning(f"⚠️ Bỏ qua ảnh không đọc được {src}: {e}")
        return None


def normalize_folder(folder_path, name):
    """
    Chuẩn hoá thư mục ảnh của 1 app/tweak/dylib: banner, ảnh chụp màn hình, video, icon (nếu lẫn vào).
    Tên chuẩn: <name>_banner.jpg · <name>_<n>.jpg · <name>.mp4. File đã chuẩn giữ nguyên số thứ tự; file mới nhận số tiếp theo.
    """
    if not os.path.isdir(folder_path):
        return
    files = sorted(os.listdir(folder_path), key=_natural)
    std_shot = re.compile(rf'^{re.escape(name)}_(\d+)\.(png|jpe?g)$', re.I)
    std_banner = re.compile(rf'^{re.escape(name)}_banner\.(png|jpe?g)$', re.I)

    imgs = [f for f in files if f.lower().endswith(IMG_EXTS)]
    vids = [f for f in files if f.lower().endswith(VID_EXTS)]

    # --- icon lẫn trong thư mục ảnh → chuyển sang data/icons/<name>.png
    for f in [f for f in imgs if re.search(r'icon|logo', f, re.I) and not std_shot.match(f)]:
        dst_png = os.path.join(config.ICON_DIR, name + ".png")
        if not (os.path.exists(dst_png) or os.path.exists(os.path.join(config.ICON_DIR, name + ".jpg"))) and HAS_PIL:
            os.makedirs(config.ICON_DIR, exist_ok=True)
            if _convert(os.path.join(folder_path, f), os.path.join(config.ICON_DIR, name), "icon"):
                logger.info(f"🔖 Icon từ {name}/{f} → icons/{name}.png")
        os.remove(os.path.join(folder_path, f)); imgs.remove(f)

    # --- banner
    banners = [f for f in imgs if re.search(r'banner', f, re.I)]
    for f in banners: imgs.remove(f)
    if banners and HAS_PIL:
        keep = next((b for b in banners if std_banner.match(b)), banners[0])
        if std_banner.match(keep):
            fix_in_place(os.path.join(folder_path, keep), "banner")
        else:
            new = _convert(os.path.join(folder_path, keep), os.path.join(folder_path, f"{name}_banner"), "banner")
            if new: os.remove(os.path.join(folder_path, keep))
        for b in banners:
            if b != keep and os.path.exists(os.path.join(folder_path, b)): os.remove(os.path.join(folder_path, b))

    # --- ảnh chụp màn hình
    if HAS_PIL:
        std = [f for f in imgs if std_shot.match(f)]
        other = [f for f in imgs if not std_shot.match(f)]
        for f in std: fix_in_place(os.path.join(folder_path, f), "shot")
        nxt = max([int(std_shot.match(f).group(1)) for f in std] or [0]) + 1
        for f in other:  # tên lộn xộn / định dạng lạ → <name>_<n>.jpg
            new = _convert(os.path.join(folder_path, f), os.path.join(folder_path, f"{name}_{nxt}"), "shot")
            if new:
                os.remove(os.path.join(folder_path, f)); nxt += 1

    # --- video: giữ 1 file, tên <name>.mp4 (H.264)
    if vids:
        keep = next((v for v in vids if v.lower() == f"{name}.mp4".lower()), vids[0])
        dst = os.path.join(folder_path, f"{name}.mp4")
        src = os.path.join(folder_path, keep)
        if keep.lower().endswith(".mp4"):
            if keep != f"{name}.mp4":
                os.replace(src, dst)
        elif shutil.which("ffmpeg"):
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-movflags", "+faststart", dst], capture_output=True)
            if r.returncode == 0 and os.path.getsize(dst) > 0:
                os.remove(src)
                logger.info(f"🎞️ Video {keep} → {name}.mp4")
            else:
                logger.warning(f"⚠️ ffmpeg lỗi với {keep}, giữ nguyên.")
        else:
            logger.warning(f"⚠️ Không có ffmpeg: không chuyển được {keep} sang mp4.")


def normalize_icons():
    """data/icons/*: sửa nội dung sai đuôi; định dạng lạ (webp/heic…) → .png; icon vuông ≤512px."""
    if not HAS_PIL or not os.path.isdir(config.ICON_DIR):
        return
    for f in sorted(os.listdir(config.ICON_DIR)):
        p = os.path.join(config.ICON_DIR, f)
        stem, ext = os.path.splitext(f)
        if not os.path.isfile(p) or ext.lower() not in IMG_EXTS:
            continue
        if ext.lower() in OK_EXTS:
            fix_in_place(p, "icon")
        else:
            new = _convert(p, os.path.join(config.ICON_DIR, stem), "icon")
            if new: os.remove(p)


def normalize_all():
    """Gọi đầu mỗi lần chạy: quét toàn bộ repo/data/icons + repo/data/images/*/."""
    if not HAS_PIL:
        logger.warning("⚠️ Chưa cài Pillow → bỏ qua chuẩn hoá ảnh (pip install pillow).")
    normalize_icons()
    if os.path.isdir(config.IMG_DIR):
        for d in sorted(os.listdir(config.IMG_DIR)):
            if os.path.isdir(os.path.join(config.IMG_DIR, d)):
                normalize_folder(os.path.join(config.IMG_DIR, d), d)
