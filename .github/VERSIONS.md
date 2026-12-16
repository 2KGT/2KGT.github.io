<!-- TỰ ĐỘNG TẠO bởi scripts/versions.py — đừng sửa tay. Muốn đổi số: sửa dòng `version:` đầu từng file. -->
# Phiên bản hệ thống build

## Hiện tại

| File | Phiên bản | Ngày | Mô tả |
|------|-----------|------|-------|
| `scripts/clean.py` | **1.3.0** | 2026-12-15 | DÙNG CHUNG — file GIỐNG HỆT ở repo build và repo kho; thêm chức năng 3 (RUN_CLEAN_PAGES): xoá lịch sử Pages (runs 'pages build and deployment' + Deployments github-pages cũ, giữ bản đang chạy) \| trước đó 1.2.0 (import notify, đổi tên từ tgbot) \| 1.1.0 (2026-12-13): báo cáo có số liệu (commit/run/cache), đếm xoá THẬT (không đếm lỗi), phân trang cache, bắt mọi lỗi → báo thất bại đúng |
| `scripts/config.py` | _chưa đánh số_ | — | — |
| `scripts/core/dylib_engine.py` | _chưa đánh số_ | — | — |
| `scripts/core/feather_engine.py` | _chưa đánh số_ | — | — |
| `scripts/core/media.py` | _chưa đánh số_ | — | — |
| `scripts/core/sileo_engine.py` | _chưa đánh số_ | — | — |
| `scripts/core/utils.py` | _chưa đánh số_ | — | — |
| `scripts/data.py` | _chưa đánh số_ | — | — |
| `scripts/gemini.py` | **1.0.0** | 2026-12-15 | DÙNG CHUNG — file này GIỐNG HỆT ở repo build và repo kho (2KGT.github.io) |
| `scripts/github.py` | _chưa đánh số_ | — | — |
| `scripts/intake.py` | **1.0.0** | 2026-11-15 | NHẬN HÀNG cho kho Sileo: đọc repo/inbox/<lô>, kiểm tra, phân loại, đặt đúng kệ debs/dylibs, ghi chú + ghi sổ |
| `scripts/logs.py` | _chưa đánh số_ | — | — |
| `scripts/main.py` | _chưa đánh số_ | — | — |
| `scripts/notify.py` | **2.1.0** | 2026-12-15 | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) \| trước đó 2.0.0: giao diện thống nhất với repo build: tiêu đề "HỆ THỐNG … THÀNH CÔNG/THẤT BẠI", vạch kẻ 22 ký tự, dòng chu trình 🔁 Build ▸ Đồng bộ ▸ Dọn dẹp, giờ kiểu "Thứ 3"; nội dung đồng bộ chuyển từ gemini.py sang đây (gemini.py nay chỉ lo AI, dùng chung với repo build); gửi có retry |
| `scripts/smart_commit.py` | **1.1.0** | 2026-11-14 | vòng thử lại pull --rebase + push (nhiều workflow / tweaks.yml cùng đẩy vào main), hủy rebase dở khi lỗi |
| `scripts/validate_repo.py` | _chưa đánh số_ | — | — |
| `scripts/version_stamp.py` | **1.1.0** | 2026-12-13 | tự GÁN 2 dòng đầu file: "# version: …" + "# <đường dẫn file>"; sổ docs/versions.json + docs/VERSIONS.md |
| `scripts/versions.py` | **1.1.0** | 2026-12-16 | thêm --stamp: tự gán version (patch+1 / 1.0.0 nếu chưa có) và ngày cho file vừa sửa; nhận cả .yaml + core/*.py (dùng chung 2 repo) \| trước đó 1.0.0: tự dựng VERSIONS.md từ dòng version trong file + git log; cảnh báo quên tăng số |
| `scripts/views.py` | **1.3.0** | 2026-12-16 | auth.html: thêm nút Google (đăng nhập + đăng ký, supabase signInWithOAuth) \| trước đó 1.2.1 \| 2026-12-15 \| thêm <meta name="generator" content="views.py 1.2.1"> vào trang apps/debs/dylibs để kiểm tra bản đang chạy (xem mã nguồn trang) \| trước đó 1.2.0: Tweaks: hàng nút lọc Rootless/Rootful/Roothide (+đếm, tự chọn bản đúng loại khi mở); Dylibs: bỏ hậu tố/nhãn arm, ẩn dòng Kiến trúc \| trước đó 1.1.0: sửa SyntaxWarning (\\. và \\/ trong chuỗi JS), Tweaks .deb phân loại Rootless/Rootful/Roothide theo kiến trúc iphoneos-arm64/arm/arm64e |
| `workflows/Auto-sync-feather-sileo.yaml` | **1.5.0** | 2026-12-16 | gộp 3 ô dọn thành MỘT ô chọn 'Dọn dẹp' (mặc định None; 'Don all' bật tất cả) \| trước đó 1.4.0 \| 2026-12-15 \| thêm ô 'Xóa lịch sử Pages' (RUN_CLEAN_PAGES) + quyền deployments: write; clean.py dùng chung với repo build \| trước đó 1.3.0: thêm GEMINI_KEY_LANE=even + GEMINI_API_KEY1…9 (xoay key chẵn/lẻ cùng repo build); notify.py + gemini.py thống nhất tên/giao diện với repo build \| trước đó 1.2.0 (2026-11-15): NHẬN HÀNG: thêm paths repo/inbox/** và bước intake.py trước main.py (phân loại, đặt kệ debs/dylibs, ghi chú, ghi sổ); các thay đổi 1.1.0 giữ nguyên |
| `workflows/Versions.yaml` | **1.1.0** | 2026-12-16 | thêm bước TỰ GÁN version+ngày (versions.py --stamp) cho file vừa sửa; workflow chỉ gán được khi có secret WORKFLOW_PAT \| trước đó 1.0.0: tự dựng .github/VERSIONS.md khi push, cảnh báo quên tăng version |

File _chưa đánh số_ sẽ được ghi số ở lần sửa tiếp theo của chính file đó.

## Lịch sử đổi phiên bản

| Ngày | File | Phiên bản | Ghi chú | Commit |
|------|------|-----------|---------|--------|
| 2026-12-16 | `workflows/Versions.yaml` | 1.1.0 (lần đầu) | thêm bước TỰ GÁN version+ngày (versions.py --stamp) cho file vừa sửa; workflow chỉ gán được khi có secret WORKFLOW_PAT \| trước đó 1.0.0: tự dựng .github/VERSIONS.md khi push, cảnh báo quên tăng version | `ef18360` |
| 2026-12-16 | `workflows/Auto-sync-feather-sileo.yaml` | 1.4.0 (lần đầu) | thêm ô 'Xóa lịch sử Pages' (RUN_CLEAN_PAGES) + quyền deployments: write; clean.py dùng chung với repo build \| trước đó 1.3.0: thêm GEMINI_KEY_LANE=even + GEMINI_API_KEY1…9 (xoay key chẵn/lẻ cùng repo build); notify.py + gemini.py thống nhất tên/giao diện với repo build \| trước đó 1.2.0 (2026-11-15): NHẬN HÀNG: thêm paths repo/inbox/** và bước intake.py trước main.py (phân loại, đặt kệ debs/dylibs, ghi chú, ghi sổ); các thay đổi 1.1.0 giữ nguyên | `1886402` |
| 2026-12-16 | `workflows/Auto-sync-feather-sileo.yaml` | 1.5.0 | gộp 3 ô dọn thành MỘT ô chọn 'Dọn dẹp' (mặc định None; 'Don all' bật tất cả) \| trước đó 1.4.0 \| 2026-12-15 \| thêm ô 'Xóa lịch sử Pages' (RUN_CLEAN_PAGES) + quyền deployments: write; clean.py dùng chung với repo build \| trước đó 1.3.0: thêm GEMINI_KEY_LANE=even + GEMINI_API_KEY1…9 (xoay key chẵn/lẻ cùng repo build); notify.py + gemini.py thống nhất tên/giao diện với repo build \| trước đó 1.2.0 (2026-11-15): NHẬN HÀNG: thêm paths repo/inbox/** và bước intake.py trước main.py (phân loại, đặt kệ debs/dylibs, ghi chú, ghi sổ); các thay đổi 1.1.0 giữ nguyên | `567b1b2` |
| 2026-12-16 | `scripts/views.py` | 1.2.1 (lần đầu) | thêm <meta name="generator" content="views.py 1.2.1"> vào trang apps/debs/dylibs để kiểm tra bản đang chạy (xem mã nguồn trang) \| trước đó 1.2.0: Tweaks: hàng nút lọc Rootless/Rootful/Roothide (+đếm, tự chọn bản đúng loại khi mở); Dylibs: bỏ hậu tố/nhãn arm, ẩn dòng Kiến trúc \| trước đó 1.1.0: sửa SyntaxWarning (\\. và \\/ trong chuỗi JS), Tweaks .deb phân loại Rootless/Rootful/Roothide theo kiến trúc iphoneos-arm64/arm/arm64e | `1886402` |
| 2026-12-16 | `scripts/views.py` | 1.3.0 | auth.html: thêm nút Google (đăng nhập + đăng ký, supabase signInWithOAuth) \| trước đó 1.2.1 \| 2026-12-15 \| thêm <meta name="generator" content="views.py 1.2.1"> vào trang apps/debs/dylibs để kiểm tra bản đang chạy (xem mã nguồn trang) \| trước đó 1.2.0: Tweaks: hàng nút lọc Rootless/Rootful/Roothide (+đếm, tự chọn bản đúng loại khi mở); Dylibs: bỏ hậu tố/nhãn arm, ẩn dòng Kiến trúc \| trước đó 1.1.0: sửa SyntaxWarning (\\. và \\/ trong chuỗi JS), Tweaks .deb phân loại Rootless/Rootful/Roothide theo kiến trúc iphoneos-arm64/arm/arm64e | `e483852` |
| 2026-12-16 | `scripts/versions.py` | 1.1.0 (lần đầu) | thêm --stamp: tự gán version (patch+1 / 1.0.0 nếu chưa có) và ngày cho file vừa sửa; nhận cả .yaml + core/*.py (dùng chung 2 repo) \| trước đó 1.0.0: tự dựng VERSIONS.md từ dòng version trong file + git log; cảnh báo quên tăng số | `756990b` |
| 2026-12-16 | `scripts/version_stamp.py` | 1.1.0 (lần đầu) | tự GÁN 2 dòng đầu file: "# version: …" + "# <đường dẫn file>"; sổ docs/versions.json + docs/VERSIONS.md | `1886402` |
| 2026-12-16 | `scripts/smart_commit.py` | 1.1.0 (lần đầu) | vòng thử lại pull --rebase + push (nhiều workflow / tweaks.yml cùng đẩy vào main), hủy rebase dở khi lỗi | `1886402` |
| 2026-12-16 | `scripts/notify.py` | 2.1.0 (lần đầu) | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) \| trước đó 2.0.0: giao diện thống nhất với repo build: tiêu đề "HỆ THỐNG … THÀNH CÔNG/THẤT BẠI", vạch kẻ 22 ký tự, dòng chu trình 🔁 Build ▸ Đồng bộ ▸ Dọn dẹp, giờ kiểu "Thứ 3"; nội dung đồng bộ chuyển từ gemini.py sang đây (gemini.py nay chỉ lo AI, dùng chung với repo build); gửi có retry | `1886402` |
| 2026-12-16 | `scripts/intake.py` | 1.0.0 (lần đầu) | NHẬN HÀNG cho kho Sileo: đọc repo/inbox/<lô>, kiểm tra, phân loại, đặt đúng kệ debs/dylibs, ghi chú + ghi sổ | `1886402` |
| 2026-12-16 | `scripts/gemini.py` | 1.0.0 (lần đầu) | DÙNG CHUNG — file này GIỐNG HỆT ở repo build và repo kho (2KGT.github.io) | `1886402` |
| 2026-12-16 | `scripts/clean.py` | 1.3.0 (lần đầu) | DÙNG CHUNG — file GIỐNG HỆT ở repo build và repo kho; thêm chức năng 3 (RUN_CLEAN_PAGES): xoá lịch sử Pages (runs 'pages build and deployment' + Deployments github-pages cũ, giữ bản đang chạy) \| trước đó 1.2.0 (import notify, đổi tên từ tgbot) \| 1.1.0 (2026-12-13): báo cáo có số liệu (commit/run/cache), đếm xoá THẬT (không đếm lỗi), phân trang cache, bắt mọi lỗi → báo thất bại đúng | `1886402` |

## Quy ước

- `MAJOR`: đổi ô nhập hoặc cách file nối với file khác. `MINOR`: thêm tính năng tương thích. `PATCH`: sửa lỗi.
- Chỉ file được sửa mới tăng số. Workflow cảnh báo nếu file bị sửa mà số không đổi.
- Workflow ghi rõ engine tối thiểu (`REQUIRES_ENGINE`) và dừng sớm ở bước `plan` nếu thiếu.
- Push sửa file trong `.github/` → workflow tự gán version (patch+1) và ngày cho file đó; muốn nâng MINOR/MAJOR thì tự sửa dòng `version:`.
- File workflow (`.github/workflows/`) chỉ tự gán được khi repo có secret `WORKFLOW_PAT`; không có thì chỉ cảnh báo.
