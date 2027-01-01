<!-- TỰ ĐỘNG TẠO bởi scripts/versions.py — đừng sửa tay. Muốn đổi số: sửa dòng `version:` đầu từng file. -->
# Phiên bản hệ thống build

## Hiện tại

| File | Phiên bản | Ngày | Mô tả |
|------|-----------|------|-------|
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
| `scripts/versions.py` | **1.3.0** | 2026-12-31 | --stamp tự dọn dòng version: chỉ giữ bản hiện tại + 1 bản gần nhất ('trước đó'), bảng VERSIONS.md chỉ hiện mô tả bản hiện tại |
| `scripts/views.py` | **1.3.0** | 2026-12-16 | auth.html: thêm nút Google (đăng nhập + đăng ký, supabase signInWithOAuth) |
| `workflows/Auto-sync-feather-sileo.yaml` | **1.6.0** | 2026-12-17 | thêm 3 bước versions.py (kiểm tra / tự gán version / dựng docs/VERSIONS.md) NGAY trong luồng đồng bộ — không cần Versions.yaml riêng (cần versions.py 1.2.0 trong .github/scripts) |

File _chưa đánh số_ sẽ được ghi số ở lần sửa tiếp theo của chính file đó.

## Lịch sử đổi phiên bản

| Ngày | File | Phiên bản | Ghi chú | Commit |
|------|------|-----------|---------|--------|
| 2027-01-01 | `workflows/Auto-sync-feather-sileo.yaml` | 1.6.0 | thêm 3 bước versions.py (kiểm tra / tự gán version / dựng docs/VERSIONS.md) NGAY trong luồng đồng bộ — không cần Versions.yaml riêng (cần versions.py 1.2.0 trong .github/scripts) | `9e896b5` |
| 2027-01-01 | `scripts/versions.py` | 1.3.0 | --stamp tự dọn dòng version: chỉ giữ bản hiện tại + 1 bản gần nhất ('trước đó'), bảng VERSIONS.md chỉ hiện mô tả bản hiện tại | `d445d4f` |
| 2027-01-01 | `scripts/notify.py` | 2.1.1 | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) | `785d9e7` |
| 2027-01-01 | `scripts/notify.py` | 2.4.0 | notify_package() viết lại theo kiểu tin build Tweak: App · phiên bản · Bundle ID · tweak đã tiêm · 📝 Mô tả cập nhật (ngày, tính năng mới/sửa lỗi của từng tweak) · nút Release/JSON; đọc dist/RELEASE_META.json (không phụ thuộc job output) | `9bd1bc4` |
| 2027-01-01 | `scripts/notify.py` | 2.4.1 | sửa SyntaxError trên Python 3.11 (dấu \\ trong f-string ở build_voice_script) | `ef653b2` |
| 2027-01-01 | `scripts/notify.py` | 2.1.1 | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) | `2932ac8` |
| 2027-01-01 | `scripts/logs.py` | 2.4.1 | tab Đồ thị/Cây dùng emoji 🎄/📚; thêm nút thả toàn bộ cây (⌄⌄) cạnh thanh trượt; thanh Giãn cách chỉ còn khung trượt (bỏ icon, −, +); Vừa khung chỉ hiện ở tab Đồ thị | `d555316` |
| 2027-01-01 | `scripts/intake.py` | 1.1.0 | nhận thêm lô 'ipas': .ipa → repo/apps/<App>/<App>_<ver>.ipa (+ ghi chú vào data/desc/apps) để feather_engine tự quét | `2297063` |
| 2027-01-01 | `scripts/core/sileo_engine.py` | 1.1.0 (lần đầu) | get_tweak_assets gọi media.resolve_assets | `aebcae5` |
| 2027-01-01 | `scripts/core/media.py` | 1.3.0 (lần đầu) | gom logic tìm/tải/làm mới ảnh dùng chung: find_local, resolve_assets, is_default (feather · sileo · dylib cùng gọi) | `aebcae5` |
| 2027-01-01 | `scripts/core/feather_engine.py` | 1.1.0 (lần đầu) | ảnh qua media.resolve_assets; icon/banner/ảnh còn mặc định được tìm lại (repo rồi App Store, 7 ngày/lần); '-' trong tên tệp hiển thị thành dấu cách | `aebcae5` |
| 2027-01-01 | `scripts/core/dylib_engine.py` | 1.1.0 (lần đầu) | get_dylib_assets gọi media.resolve_assets | `aebcae5` |
| 2026-12-25 | `scripts/logs.py` | 2.3.0 | thanh Giãn cách: icon giãn cách ở góc trái, nút − và + hai bên thanh trượt (chạm để tăng/giảm từng nấc) | `8cbe121` |
| 2026-12-25 | `scripts/logs.py` | 2.4.0 | tab Đồ thị/Cây dùng emoji 🌲/📚; thêm nút thả toàn bộ cây (⌄⌄) cạnh thanh trượt; thanh Giãn cách chỉ còn khung trượt (bỏ icon, −, +); Vừa khung chỉ hiện ở tab Đồ thị | `035f003` |
| 2026-12-25 | `scripts/core/describe.py` | 1.1.1 | sửa: dấu ngăn '━━ Cập nhật tự động ━━' (deb_desc.py) không được nhận → mô tả sản phẩm rỗng/lẫn khối cập nhật; nhận mục 'Chú ý'/'Ghi chú'; nhận dòng 'Yêu cầu: iOS …' | `ad4451c` |
| 2026-12-17 | `workflows/Auto-sync-feather-sileo.yaml` | 1.5.0 (lần đầu) | gộp 3 ô dọn thành MỘT ô chọn 'Dọn dẹp' (mặc định None; 'Don all' bật tất cả) | `42573b9` |
| 2026-12-17 | `scripts/views.py` | 1.3.0 (lần đầu) | auth.html: thêm nút Google (đăng nhập + đăng ký, supabase signInWithOAuth) | `42573b9` |
| 2026-12-17 | `scripts/versions.py` | 1.2.0 (lần đầu) | VERSIONS.md chuyển từ .github/ sang docs/ (gom file tự sinh về một chỗ) | `42573b9` |
| 2026-12-17 | `scripts/smart_commit.py` | 1.1.0 (lần đầu) | vòng thử lại pull --rebase + push (nhiều workflow / tweaks.yml cùng đẩy vào main), hủy rebase dở khi lỗi | `42573b9` |
| 2026-12-17 | `scripts/notify.py` | 2.1.0 (lần đầu) | notify_clean nhận số liệu thật + run_pages từ clean.py dùng chung (trước đó luôn in 'đã xoá' cố định) | `42573b9` |
| 2026-12-17 | `scripts/logs.py` | 2.0.0 (lần đầu) | giao diện tree.html thiết kế lại (header thẻ, tab phân đoạn, nút đều, chip chú thích, thẻ thông tin khi chạm, bán kính nút theo nhãn); info.md gọn | `42573b9` |
| 2026-12-17 | `scripts/intake.py` | 1.0.0 (lần đầu) | NHẬN HÀNG cho kho Sileo: đọc repo/inbox/<lô>, kiểm tra, phân loại, đặt đúng kệ debs/dylibs, ghi chú + ghi sổ | `42573b9` |
| 2026-12-17 | `scripts/gemini.py` | 1.0.0 (lần đầu) | DÙNG CHUNG — file này GIỐNG HỆT ở repo build và repo kho (2KGT.github.io) | `42573b9` |
| 2026-12-17 | `scripts/core/describe.py` | 1.0.0 (lần đầu) | Chuẩn hoá nội dung hiển thị dùng chung cho dylib / deb / ipa: tinh gọn mô tả + "Có gì mới", thống nhất nhà phát triển, phiên bản, loại tệp | `42573b9` |
| 2026-12-17 | `scripts/clean.py` | 1.3.0 (lần đầu) | DÙNG CHUNG — file GIỐNG HỆT ở repo build và repo kho; thêm chức năng 3 (RUN_CLEAN_PAGES): xoá lịch sử Pages (runs 'pages build and deployment' + Deployments github-pages cũ, giữ bản đang chạy) | `42573b9` |

## Quy ước

- `MAJOR`: đổi ô nhập hoặc cách file nối với file khác. `MINOR`: thêm tính năng tương thích. `PATCH`: sửa lỗi.
- Chỉ file được sửa mới tăng số. Workflow cảnh báo nếu file bị sửa mà số không đổi.
- Workflow ghi rõ engine tối thiểu (`REQUIRES_ENGINE`) và dừng sớm ở bước `plan` nếu thiếu.
- Push sửa file trong `.github/` → workflow tự gán version (patch+1) và ngày cho file đó; muốn nâng MINOR/MAJOR thì tự sửa dòng `version:`.
- File workflow (`.github/workflows/`) chỉ tự gán được khi repo có secret `WORKFLOW_PAT`; không có thì chỉ cảnh báo.
