# Lịch sử phiên bản — FC-FastCapture

Theo chuẩn [Keep a Changelog](https://keepachangelog.com/vi/1.1.0/) + [Semantic Versioning](https://semver.org/lang/vi/) (vX.Y.Z: X lớn, Y tính năng, Z vá lỗi).
Nền tảng: macOS (Apple Silicon + Intel) · Windows x64. Tải bản mới nhất: [releases/latest](https://github.com/thanghuyenduc10x/fc-fastcapture/releases/latest).

---

## [1.7.0] — chưa phát hành
### Thêm
- **Cập nhật ngay trong app**: app tự kiểm tra bản mới khi mở và 6 giờ một lần. Có bản mới thì hiện thẻ thông báo ở góc màn hình → bấm **Cập nhật ngay** → tải, kiểm chữ ký, cài đè và tự mở lại. Có thêm dòng "Kiểm tra cập nhật" trong menu và ô Cập nhật trong Cài đặt. Từ bản này trở đi không phải tải và cài lại bằng tay nữa.
### Đổi
- **Giao diện sáng 10X** cho cả app: nền kem, thẻ trắng, một màu nhấn cam đất, chữ Fraunces và Be Vietnam Pro (đóng kèm app), bộ biểu tượng mới nét 1.6, hiệu ứng hiện cửa sổ và rê chuột (tắt theo "Giảm chuyển động" của máy).
### Bảo mật
- Gói cập nhật được ký Ed25519; app kiểm chữ ký và SHA-256 trước khi cài, sai là không cài. Khoá riêng chỉ nằm trên máy phát hành.
### Lưu ý
- Người đang dùng bản 1.6.1 trở về trước phải cài tay bản 1.7.0 một lần để có tính năng này.

## [1.6.1] — 2026-08-01 · Hotfix
### Sửa
- **Windows: hết cảnh "thoát tray là mất app, phải cài lại"** — .exe portable giờ **tự cài vào máy ở lần chạy đầu** (`%LOCALAPPDATA%\Programs\FC-FastCapture`) + tạo **shortcut Start Menu**; khởi-động-cùng-Windows (Run key) trỏ vào bản đã cài thay vì Downloads/temp (dọn thư mục không còn làm hỏng). Thoát từ tray → mở lại từ Start Menu như app cài đặt bình thường.

## [1.6] — 2026-07-23
### Thêm
- **Mode 8 "Chụp cuộn"** — ⌘8 / Ctrl+Alt+8: kéo chọn vùng đang cuộn (khung chat, trang dài) → app **tự cuộn xuống đều đặn** và chụp liên tục → **click chuột trái để dừng** (hoặc tự dừng khi hết trang) → các khung được **ghép thành 1 ảnh dài liền mạch** → mở thẳng editor (Mode 2) để sửa/copy/lưu. Trong lúc chọn và cuộn, vùng chụp sáng nổi bật, phần còn lại mờ đi.
- Ghép ảnh thông minh: dò vùng chồng lấp giữa các khung (thuần numpy), **tự loại thanh dính** trên/dưới lỡ khoanh phải (header/ô nhập), giữ nguyên bề rộng vùng đã chọn; tự bỏ khung trùng khi trang đứng yên.
- Nút Mode 8 trên thanh nổi (icon khung + mũi tên xuống) + hàng menu tray + hàng phím tắt trong Settings.
### Ghi chú kỹ thuật
- Cuộn tổng hợp pixel-unit tốc độ đều (không phụ thuộc con lăn); click-dừng được "nuốt" nên không lọt vào app bên dưới; trần an toàn 400 khung.

## [1.5] — 2026-07-21
### Thêm
- **Mode 7 "Quét lấy chữ" (OCR)** — ⌘7 / Ctrl+Alt+7: quét vùng màn hình → nhận diện chữ (qua OpenRouter, hỗ trợ tiếng Việt có dấu) → popup xem–sửa–chọn lại → ⌘↵ sao chép / Esc thoát. Gọi mạng trong luồng riêng nên app không đơ. Nút OCR trên thanh nổi + hàng trong menu + Settings (nhập API key, che ●●●).
### Bảo mật
- API key nhập trong Settings, lưu **cục bộ từng máy**, không commit/log. Ảnh gửi lên dịch vụ khi dùng Mode 7 (có cảnh báo trong Settings).

## [1.4] — 2026-07-15
### Thêm
- Nút **Mode 6 "Chụp + tự lưu"** trên thanh nổi (icon thư mục + mũi tên).

## [1.3.1] — 2026-07-15 · Hotfix
### Sửa
- **Vết đen kẹt che màn hình** (macOS): cửa sổ toast đã đóng bị cơ chế ghim-fullscreen "dựng dậy" ở tầng cao nhất thành khối đen bất tử, rút màn hình thì di cư sang màn khác. Vá 3 lớp (chỉ ghim cửa sổ đang hiển thị · tự huỷ triệt để khi đóng · watchdog).

## [1.3] — 2026-07-15
### Thêm
- **Mode 6 "Chụp + tự lưu"** — ⌘6 / Ctrl+Alt+6: chọn vùng → tự lưu PNG vào thư mục cố định (lần đầu hỏi thư mục, sau lưu thẳng) + copy clipboard; trùng tên cùng giây → hậu tố -1/-2.
### Sửa
- **Mode 3**: hộp nhập kích thước không còn bị "nướng" vào ảnh chụp.
- **RAM quay GIF giảm ~9×** (thu nhỏ khung ngay lúc quay thay vì lúc xuất) — chất lượng file không đổi.

## [1.2] — 2026-07-15
### Thêm
- **Công cụ Vẽ tay** trong editor (nét đặc, mượt, 1 click = chấm).
- **Chụp/quay GIF khi app khác đang toàn màn hình** (macOS) — không văng khỏi fullscreen. Chuyển thành app menu-bar (không icon Dock, như CleanShot).
### Sửa
- Viền editor sáng nổi bật; ESC editor ổn định.

## [1.1] — 2026-07-03
### Thêm
- **Freeze-first**: bấm phím → cả màn hình đóng băng tức thì → chọn vùng trên ảnh đóng băng (bắt được khoảnh khắc nhanh).
### Sửa
- **Lỗi lệch toạ độ vùng chụp trên Windows** ở scaling 125/150% (ca Asus Vivobook) — nguyên nhân logical↔physical pixel; kèm bộ test DPI chạy được ngay trên Mac.

## [1.0] — 2026-06-30 → 2026-07-01
### Thêm
- Bản đầu: chụp màn hình 5 chế độ (nhanh / edit / khoá kích thước / cửa sổ / quay GIF) + editor chú thích + thanh nổi + phím tắt toàn cục.
- **macOS Apple Silicon** (30/06) → **macOS Intel** + **Windows x64** (01/07): mở rộng đủ 3 nền, phát hành qua GitHub Releases + landing 10x-lifeos.com.

---
*Mỗi bản phát hành = một mục ở đây. Bản pre-release (đang test nội bộ) không lên "latest" cho tới khi qua kiểm thử 2 nền.*
