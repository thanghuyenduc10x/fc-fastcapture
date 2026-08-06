"""
winsetup.py — Windows self-install (v1.6.1).

Bài toán (bug người dùng báo): .exe là bản PORTABLE — chạy từ Downloads (hoặc
temp của trình duyệt), thoát khỏi tray là "mất app, phải cài lại": không có gì
trong Start Menu, và Run-key autolaunch trỏ vào đường dẫn tạm (dọn là hỏng).

Fix kiểu macOS (.dmg → Applications): lần chạy ĐẦU từ vị trí lạ, exe TỰ CÀI:
  1. copy chính nó → %LOCALAPPDATA%\\Programs\\FC-FastCapture\\FC-FastCapture.exe
  2. tạo shortcut Start Menu (mở lại được sau khi thoát tray)
  3. autolaunch (HKCU Run) từ nay trỏ vào BẢN ĐÃ CÀI (autolaunch.py hỏi
     installed_exe() trước) — sống sót qua dọn Downloads/temp.
Instance đang chạy CỨ CHẠY TIẾP (không relaunch — tránh đụng single-instance
lock); từ lần sau người dùng mở qua Start Menu / tự chạy lúc đăng nhập.

Thuần stdlib (shutil/subprocess/os) — an toàn import mọi nền; mọi hàm nuốt lỗi
(cài thất bại thì app vẫn chạy portable như cũ, không tệ hơn hiện trạng).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

_IS_WIN = sys.platform.startswith("win")

APP_NAME = "FC-FastCapture"


def _install_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser(
        r"~\AppData\Local")
    return os.path.join(base, "Programs", APP_NAME)


def installed_exe():
    """Đường dẫn exe ĐÃ CÀI nếu tồn tại, else None (autolaunch dùng hàm này)."""
    if not _IS_WIN:
        return None
    p = os.path.join(_install_dir(), APP_NAME + ".exe")
    return p if os.path.isfile(p) else None


def _start_menu_lnk():
    appdata = os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu",
                        "Programs", APP_NAME + ".lnk")


def _make_shortcut(lnk, target):
    """Tạo .lnk qua WScript.Shell (PowerShell) — không cần dependency COM."""
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
          "$s.TargetPath='%s';$s.WorkingDirectory='%s';$s.Save()"
          % (lnk.replace("'", "''"), target.replace("'", "''"),
             os.path.dirname(target).replace("'", "''")))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   check=True, creationflags=0x08000000, timeout=30)  # no window


def ensure_installed():
    """Gọi 1 lần lúc app khởi động (Windows). Trả:
    "installed-now" (vừa tự cài) · "already" (đang chạy bản cài / đã có) ·
    None (không áp dụng / lỗi — chạy portable tiếp)."""
    if not _IS_WIN or not getattr(sys, "frozen", False):
        return None
    try:
        cur = os.path.abspath(sys.executable)
        dest_dir = _install_dir()
        dest = os.path.join(dest_dir, APP_NAME + ".exe")
        if os.path.normcase(cur) == os.path.normcase(dest):
            # Đang chạy bản đã cài — đảm bảo shortcut còn (user có thể đã xoá).
            if not os.path.isfile(_start_menu_lnk()):
                try:
                    _make_shortcut(_start_menu_lnk(), dest)
                except Exception:
                    pass
            return "already"
        os.makedirs(dest_dir, exist_ok=True)
        # copy2 có thể fail nếu bản cài đang chạy (WinError 32) → bỏ qua, coi như đã có.
        try:
            shutil.copy2(cur, dest)
        except OSError:
            return "already" if os.path.isfile(dest) else None
        _make_shortcut(_start_menu_lnk(), dest)
        return "installed-now"
    except Exception:
        return None
