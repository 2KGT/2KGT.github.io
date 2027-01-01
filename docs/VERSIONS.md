<!-- TỰ ĐỘNG TẠO bởi scripts/versions.py — đừng sửa tay. Muốn đổi số: sửa dòng `version:` đầu từng file. -->
# Phiên bản hệ thống build

## Hiện tại

| File | Phiên bản | Ngày | Mô tả |
|------|-----------|------|-------|
| `ISSUE_TEMPLATE/config.yml` | _chưa đánh số_ | — | — |
| `ISSUE_TEMPLATE/en_bug_report.yml` | _chưa đánh số_ | — | — |
| `ISSUE_TEMPLATE/en_feature_request.yml` | _chưa đánh số_ | — | — |
| `ISSUE_TEMPLATE/vi_bug.yml` | _chưa đánh số_ | — | — |
| `ISSUE_TEMPLATE/vi_feature.yml` | _chưa đánh số_ | — | — |
| `scripts/clean.py` | **1.3.0** | 2026-12-15 | DÙNG CHUNG — file GIỐNG HỆT ở repo build và repo kho; thêm chức năng 3 (RUN_CLEAN_PAGES): xoá lịch sử Pages (runs 'pages build and deployment' + Deployments github-pages cũ, giữ bản đang chạy) |
| `scripts/config.py` | _chưa đánh số_ | — | — |
| `scripts/core/describe.py` | **1.1.1** | 2026-12-25 | sửa: dấu ngăn '━━ Cập nhật tự động ━━' (deb_desc.py) không được nhận → mô tả sản phẩm rỗng/lẫn khối cập nhật; nhận mục 'Chú ý'/'Ghi chú'; nhận dòng 'Yêu cầu: iOS …' |
| `scripts/core/dylib_engine.py` | **1.1.0** | 2027-01-01 | get_dylib_assets gọi media.resolve_assets |
| `scripts/core/feather_engine.py` | **1.1.0** | 2027-01-01 | ảnh qua media.resolve_assets; icon/banner/ảnh còn mặc định được tìm lại (repo rồi App Store, 7 ngày/lần); '-' trong tên tệp hiển thị thành dấu cách |
| `scripts/core/media.py` | **1.3.0** | 2027-01-01 | gom logic tìm/tải/làm mới ảnh dùng chung: find_local, resolve_assets, is_default (feather · sileo · dylib cùng gọi) |
| `scripts/core/sileo_engine.py` | **1.1.0** | 2027-01-01 | get_tweak_assets gọi media.resolve_assets |
| `scripts/core/utils.py` | _chưa đánh số_ | — | — |
| `scripts/data.py` | _chưa đánh số_ | — | — |
| `scripts/gemini.py` | **1.0.0** | 2026-12-15 | DÙNG CHUNG — file này GIỐNG HỆT ở repo build và repo kho (2KGT.github.io) |
| `scripts/github.py` | _chưa đánh số_ | — | — |
| `scripts/intake.py` | **1.1.0** | 2026-12-16 | nhận thêm lô 'ipas': .ipa → repo/apps/<App>/<App>_<ver>.ipa (+ ghi chú vào data/desc/apps) để feather_engine tự quét |
| `scripts/logs.py` | **2.4.1** | 2026-12-26 | tab Đồ thị/Cây dùng emoji 🎄/📚; thêm nút thả toàn bộ cây (⌄⌄) cạnh thanh trượt; thanh Giãn cách chỉ còn khung trượt (bỏ icon, −, +); Vừa khung chỉ hiện ở tab Đồ thị |
| `scripts/main.py` | _chưa đánh số_ | — | — |
| `scripts/notify.py` | **2.1.1** | 2027-01-01 | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) |
| `scripts/smart_commit.py` | **1.1.0** | 2026-11-14 | vòng thử lại pull --rebase + push (nhiều workflow / tweaks.yml cùng đẩy vào main), hủy rebase dở khi lỗi |
| `scripts/validate_repo.py` | _chưa đánh số_ | — | — |
| `scripts/versions.py` | **1.4.0** | 2027-01-01 | tự gán thêm dòng '# <đường dẫn thật của file>' ngay dưới dòng version (thay version_stamp.py); thêm --paths điền một lần cho mọi file; theo dõi cả .github/ISSUE_TEMPLATE |
| `scripts/views.py` | **1.3.0** | 2026-12-16 | auth.html: thêm nút Google (đăng nhập + đăng ký, supabase signInWithOAuth) |
| `workflows/Auto-sync-feather-sileo.yaml` | **1.6.0** | 2026-12-17 | thêm 3 bước versions.py (kiểm tra / tự gán version / dựng docs/VERSIONS.md) NGAY trong luồng đồng bộ — không cần Versions.yaml riêng (cần versions.py 1.2.0 trong .github/scripts) |

File _chưa đánh số_ sẽ được ghi số ở lần sửa tiếp theo của chính file đó.

## Lịch sử đổi phiên bản

| Ngày | File | Phiên bản | Ghi chú | Commit |
|------|------|-----------|---------|--------|
| 2027-01-01 | `workflows/Auto-sync-feather-sileo.yaml` | 1.6.0 (lần đầu) | thêm 3 bước versions.py (kiểm tra / tự gán version / dựng docs/VERSIONS.md) NGAY trong luồng đồng bộ — không cần Versions.yaml riêng (cần versions.py 1.2.0 trong .github/scripts) | `100cc14` |
| 2027-01-01 | `scripts/views.py` | 1.3.0 (lần đầu) | auth.html: thêm nút Google (đăng nhập + đăng ký, supabase signInWithOAuth) | `100cc14` |
| 2027-01-01 | `scripts/versions.py` | 1.3.0 (lần đầu) | --stamp tự dọn dòng version: chỉ giữ bản hiện tại + 1 bản gần nhất ('trước đó'), bảng VERSIONS.md chỉ hiện mô tả bản hiện tại | `100cc14` |
| 2027-01-01 | `scripts/versions.py` | 1.4.0 | tự gán thêm dòng '# <đường dẫn thật của file>' ngay dưới dòng version (thay version_stamp.py); thêm --paths điền một lần cho mọi file; theo dõi cả .github/ISSUE_TEMPLATE | `5179faa` |
| 2027-01-01 | `scripts/smart_commit.py` | 1.1.0 (lần đầu) | vòng thử lại pull --rebase + push (nhiều workflow / tweaks.yml cùng đẩy vào main), hủy rebase dở khi lỗi | `100cc14` |
| 2027-01-01 | `scripts/notify.py` | 2.1.1 (lần đầu) | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) | `100cc14` |
| 2027-01-01 | `scripts/logs.py` | 2.4.1 (lần đầu) | tab Đồ thị/Cây dùng emoji 🎄/📚; thêm nút thả toàn bộ cây (⌄⌄) cạnh thanh trượt; thanh Giãn cách chỉ còn khung trượt (bỏ icon, −, +); Vừa khung chỉ hiện ở tab Đồ thị | `100cc14` |
| 2027-01-01 | `scripts/intake.py` | 1.1.0 (lần đầu) | nhận thêm lô 'ipas': .ipa → repo/apps/<App>/<App>_<ver>.ipa (+ ghi chú vào data/desc/apps) để feather_engine tự quét | `100cc14` |
| 2027-01-01 | `scripts/gemini.py` | 1.0.0 (lần đầu) | DÙNG CHUNG — file này GIỐNG HỆT ở repo build và repo kho (2KGT.github.io) | `100cc14` |
| 2027-01-01 | `scripts/core/sileo_engine.py` | 1.1.0 (lần đầu) | get_tweak_assets gọi media.resolve_assets | `100cc14` |
| 2027-01-01 | `scripts/core/media.py` | 1.3.0 (lần đầu) | gom logic tìm/tải/làm mới ảnh dùng chung: find_local, resolve_assets, is_default (feather · sileo · dylib cùng gọi) | `100cc14` |
| 2027-01-01 | `scripts/core/feather_engine.py` | 1.1.0 (lần đầu) | ảnh qua media.resolve_assets; icon/banner/ảnh còn mặc định được tìm lại (repo rồi App Store, 7 ngày/lần); '-' trong tên tệp hiển thị thành dấu cách | `100cc14` |
| 2027-01-01 | `scripts/core/dylib_engine.py` | 1.1.0 (lần đầu) | get_dylib_assets gọi media.resolve_assets | `100cc14` |
| 2027-01-01 | `scripts/core/describe.py` | 1.1.1 (lần đầu) | sửa: dấu ngăn '━━ Cập nhật tự động ━━' (deb_desc.py) không được nhận → mô tả sản phẩm rỗng/lẫn khối cập nhật; nhận mục 'Chú ý'/'Ghi chú'; nhận dòng 'Yêu cầu: iOS …' | `100cc14` |
| 2027-01-01 | `scripts/clean.py` | 1.3.0 (lần đầu) | DÙNG CHUNG — file GIỐNG HỆT ở repo build và repo kho; thêm chức năng 3 (RUN_CLEAN_PAGES): xoá lịch sử Pages (runs 'pages build and deployment' + Deployments github-pages cũ, giữ bản đang chạy) | `100cc14` |

## Quy ước

- `MAJOR`: đổi ô nhập hoặc cách file nối với file khác. `MINOR`: thêm tính năng tương thích. `PATCH`: sửa lỗi.
- Chỉ file được sửa mới tăng số. Workflow cảnh báo nếu file bị sửa mà số không đổi.
- Workflow ghi rõ engine tối thiểu (`REQUIRES_ENGINE`) và dừng sớm ở bước `plan` nếu thiếu.
- Push sửa file trong `.github/` → workflow tự gán version (patch+1) và ngày cho file đó; muốn nâng MINOR/MAJOR thì tự sửa dòng `version:`.
- File workflow (`.github/workflows/`) chỉ tự gán được khi repo có secret `WORKFLOW_PAT`; không có thì chỉ cảnh báo.
