#!/usr/bin/env python3
# version: 1.1.0 | 2026-12-13 | tự GÁN 2 dòng đầu file: "# version: …" + "# <đường dẫn file>"; sổ docs/versions.json + docs/VERSIONS.md
# .github/scripts/version_stamp.py
"""
version_stamp.py — Sổ phiên bản tự động cho các file hệ thống (KHÔNG sửa file nguồn).

Mỗi file được quản lý luôn có 2 dòng chú thích ngay đầu (sau shebang / dòng coding nếu có), KHÔNG ảnh hưởng code:
    # version: 1.2.0 | 2026-11-15 | ghi chú của bạn
    # .github/scripts/config.py          ← đường dẫn THẬT của file; copy sang chỗ khác là tự sửa lại / cảnh báo
  • Nội dung đổi → tự tăng patch (1.2.0 → 1.2.1) và ghi ngày; ghi chú (phần sau dấu | thứ hai) được GIỮ NGUYÊN.
  • Bạn tự nâng số trong dòng "# version:" → nhận số của bạn.
  • Hai dòng này KHÔNG tính vào mã băm → tự gán xong không tạo vòng lặp "đổi → chạy lại → đổi".
  • .github/workflows/*: GITHUB_TOKEN không được đẩy thay đổi vào đây (GitHub chặn) → chỉ ghi sổ + cảnh báo; muốn tự gán cả workflow
    thì checkout bằng PAT có quyền `workflow` và đặt env STAMP_WORKFLOWS=1.
Sổ: docs/versions.json (máy đọc) + docs/VERSIONS.md (bảng gọn cho điện thoại + 30 thay đổi gần nhất).
Chạy tay: python3 .github/scripts/version_stamp.py [--check]   (--check: chỉ in thay đổi, không ghi gì)
"""
import datetime
import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRACK = (".github/scripts/**/*.py", ".github/scripts/*.py", ".github/workflows/*.yml", ".github/workflows/*.yaml",
         ".github/ISSUE_TEMPLATE/*.yml")
MANIFEST = "docs/versions.json"
REPORT = "docs/VERSIONS.md"
HEADER_RE = re.compile(r'^#\s*version:\s*(\d+(?:\.\d+)*)\s*(?:\|\s*([\d-]+))?\s*(?:\|\s*(.*))?$')
MAX_HISTORY = 30


def now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime("%Y-%m-%d %H:%M")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
        return f.read().replace("\r\n", "\n")


PATH_RE = re.compile(r'^#\s*\.?[\w.\-/ ]+\.(?:py|ya?ml)\s*$')
CODING_RE = re.compile(r'^#.*coding[:=]')


def split_header(text):
    """Trả về (header_version, header_note, nội dung đã BỎ dòng '# version:' và dòng '# <đường dẫn>' ở đầu file)."""
    lines = text.split("\n")
    hv, note, drop = None, "", []
    for i in range(min(5, len(lines))):
        t = lines[i].strip()
        m = HEADER_RE.match(t)
        if m and hv is None:
            hv, note = m.group(1), (m.group(3) or "").strip()
            drop.append(i)
        elif PATH_RE.match(t):
            drop.append(i)
    return hv, note, "\n".join(l for i, l in enumerate(lines) if i not in drop)


def header_date(text):
    for l in text.split("\n")[:5]:
        m = HEADER_RE.match(l.strip())
        if m and m.group(2):
            return m.group(2)
    return None


def apply_header(text, path, ver, date, note):
    """Ghi lại 2 dòng đầu file (version + đường dẫn). Giữ shebang & dòng coding ở trên cùng. Trả về text mới."""
    lines = text.split("\n")
    drop = [i for i in range(min(5, len(lines))) if HEADER_RE.match(lines[i].strip()) or PATH_RE.match(lines[i].strip())]
    rest = [l for i, l in enumerate(lines) if i not in drop]
    keep = 0
    while keep < min(2, len(rest)) and (rest[keep].startswith("#!") or CODING_RE.match(rest[keep])):
        keep += 1
    head = f"# version: {ver} | {date}" + (f" | {note}" if note else "")
    return "\n".join(rest[:keep] + [head, f"# {path}"] + rest[keep:])


def vt(v):
    return tuple(int(x) for x in str(v).split(".") if x.isdigit()) or (0,)


def bump(v):
    p = [int(x) for x in str(v).split(".") if x.isdigit()] or [1, 0, 0]
    while len(p) < 3:
        p.append(0)
    p[2] += 1
    return ".".join(map(str, p))


def tracked_files():
    out = set()
    for pat in TRACK:
        for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
            if os.path.isfile(p) and "__pycache__" not in p:
                out.add(os.path.relpath(p, ROOT).replace(os.sep, "/"))
    return sorted(out)


def run(check_only=False):
    mpath = os.path.join(ROOT, MANIFEST)
    try:
        old = json.load(open(mpath, encoding="utf-8"))
    except Exception:
        old = {}
    files_old, history = old.get("files", {}), old.get("history", [])
    files_new, events = {}, []
    stamp = now()
    for path in tracked_files():
        text = read(path)
        hv, note, body = split_header(text)
        h = hashlib.sha256(body.encode("utf-8")).hexdigest()[:10]
        prev = files_old.get(path)
        if prev is None:   # lần đầu thấy file: ghi mốc, giữ số version của header (hoặc 1.0.0)
            hd = header_date(text)
            ver, when, n = hv or "1.0.0", (hd + " 00:00" if hd else stamp), note
            if old:        # sổ đã tồn tại → đây là file MỚI
                events.append({"file": path, "to": ver, "at": stamp, "what": "file mới", "note": note})
            files_new[path] = {"version": ver, "hash": h, "updated": when, "note": n, "header": hv or ""}
            continue
        ver, when, n = prev["version"], prev["updated"], prev.get("note", "")
        if h == prev["hash"] and hv and vt(hv) > vt(ver):   # chỉ đổi dòng '# version:' → nhận số bạn nâng tay
            events.append({"file": path, "from": ver, "to": hv, "at": stamp, "what": "nâng số thủ công", "note": note})
            ver, when, n = hv, stamp, note or n
        if h != prev["hash"]:
            if hv and vt(hv) > vt(ver):
                new = hv                       # bạn tự nâng số → tôn trọng
            else:
                new = bump(ver)                # tự tăng patch
            stale = False
            events.append({"file": path, "from": ver, "to": new, "at": stamp, "what": "nội dung đổi",
                           "note": note, "stale_header": stale})
            ver, when, n = new, stamp, note or n
        files_new[path] = {"version": ver, "hash": h, "updated": when, "note": n, "header": hv or ""}
    # ── Tự GÁN 2 dòng đầu file (version + đường dẫn) ──
    stamp_wf = os.environ.get("STAMP_WORKFLOWS") == "1"
    for path, v in files_new.items():
        is_wf = path.startswith(".github/workflows/")
        text = read(path)
        want = apply_header(text, path, v["version"], v["updated"][:10], v.get("note", ""))
        if want == text:
            continue
        if is_wf and not stamp_wf:
            hv, _, _ = split_header(text)
            if not any(l.strip() == f"# {path}" for l in text.split("\n")[:5]):
                print(f"⚠️ {path}: dòng '# <đường dẫn>' thiếu/sai (workflow không tự gán được, hãy sửa tay thành '# {path}')")
            continue
        if not check_only:
            with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
                f.write(want)
            print(f"🏷️ Gán header: {path}")
        v["header"] = v["version"]
    for path in files_old:
        if path not in files_new and old:
            events.append({"file": path, "from": files_old[path]["version"], "at": stamp, "what": "đã xoá"})

    if events:
        history = (events + history)[:MAX_HISTORY]
        for e in events:
            flag = " ⚠️ dòng '# version:' trong file chưa cập nhật" if e.get("stale_header") else ""
            print(f"🔖 {e['file']}: {e.get('from', '—')} → {e.get('to', '—')} ({e['what']}){flag}")
    else:
        print("🔖 Không có file nào đổi nội dung.")
    if check_only:
        return events

    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump({"files": files_new, "history": history}, f, ensure_ascii=False, indent=1, sort_keys=True)
    md = ["# 🔖 Sổ phiên bản hệ thống", "", "_Tự động tạo bởi `version_stamp.py` — không sửa tay._", "",
          "| File | Phiên bản | Cập nhật | Ghi chú |", "|---|---|---|---|"]
    for p, v in sorted(files_new.items()):
        md.append(f"| `{p.replace('.github/', '')}` | **{v['version']}** | {v['updated']} | {v.get('note', '')} |")
    md += ["", f"## 🕘 {len(history)} thay đổi gần nhất", "", "| Lúc | File | Từ → Đến | Loại |", "|---|---|---|---|"]
    for e in history:
        flag = " ⚠️" if e.get("stale_header") else ""
        md.append(f"| {e['at']} | `{e['file'].replace('.github/', '')}` | {e.get('from', '—')} → {e.get('to', '—')} | {e['what']}{flag} |")
    md += ["", "⚠️ = file đã đổi nhưng dòng `# version:` đầu file chưa được nâng; sổ vẫn tự tăng số.", ""]
    with open(os.path.join(ROOT, REPORT), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    return events


if __name__ == "__main__":
    run(check_only="--check" in sys.argv)
