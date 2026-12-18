"""
updater.py — Cập nhật ngay trong app (từ v1.7), cùng cách 10xTyping làm.

Luồng: đọc `latest.json` trên release mới nhất của repo công khai → so phiên bản
→ tải gói của đúng loại máy → kiểm SHA-256 + chữ ký Ed25519 (khoá công khai cài
sẵn trong app) → cài đè rồi mở lại app. Người dùng không phải tải file và cài
lại bằng tay nữa.

- macOS: gói `.zip` chứa nguyên `FC-FastCapture.app`. Một script nhỏ chờ app
  thoát, đổi bản cũ sang bản mới, gỡ cờ quarantine, mở lại. Chữ ký codesign
  "FC-FastCapture Dev" giữ nguyên giữa các bản nên quyền Quay màn hình và Trợ
  năng KHÔNG bị hỏi lại.
- Windows: gói là `.exe` một tệp. Script `.cmd` chờ app thoát, chép đè lên bản
  đã cài (%LOCALAPPDATA%\\Programs\\FC-FastCapture) rồi mở lại.

Không có Qt ở đây (kiểm thử được không cần màn hình). Giao diện ở update_ui.py.
Phát hành: scripts/lam-latest-json.py ký gói và sinh latest.json.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

import theme

MANIFEST_URL = ("https://github.com/thanghuyenduc10x/fc-fastcapture/"
                "releases/latest/download/latest.json")

# Khoá công khai Ed25519 (32 byte, base64) của khoá ký cập nhật. Khoá riêng
# nằm ở ~/.fc-fastcapture/updater-key.pem trên máy phát hành, KHÔNG vào repo.
# Rỗng = app chưa được gắn khoá: kiểm tra vẫn chạy nhưng không cho cài.
PUBKEY_B64 = "KC3RxN31Mh+crhC57ZaJaUHkX0nug/i5fUsXEbrBS6A="   # tạo 19/12/2026

_UA = "FC-FastCapture-Updater/%s" % theme.APP_VERSION
_IS_WIN = sys.platform.startswith("win")
_IS_MAC = sys.platform == "darwin"


class UpdateError(Exception):
    """Lỗi kèm câu tiếng Việt người dùng đọc hiểu được."""


# ─────────────────────────────────────────────────────────────────────────────
# Phiên bản, loại máy, thông điệp ký
# ─────────────────────────────────────────────────────────────────────────────
def parse_version(v):
    """'v1.7.0' → (1, 7, 0). Phần không phải số bị bỏ."""
    v = str(v or "").strip().lstrip("vV")
    out = []
    for part in v.split("."):
        num = ""
        for ch in part:
            if ch.isdigit():
                num += ch
            else:
                break
        out.append(int(num) if num else 0)
    while len(out) < 3:
        out.append(0)
    return tuple(out[:3])


def is_newer(remote, local=None):
    return parse_version(remote) > parse_version(local or theme.APP_VERSION)


def platform_key():
    """darwin-aarch64 | darwin-x86_64 | windows-x86_64 | None."""
    m = platform.machine().lower()
    arch = "aarch64" if m in ("arm64", "aarch64") else "x86_64"
    if _IS_MAC:
        return "darwin-" + arch
    if _IS_WIN:
        return "windows-x86_64"
    return None


def signed_message(version, plat, sha256_hex):
    """Chuỗi được ký: gắn chặt phiên bản + loại máy + băm của gói, nên không
    thể lấy chữ ký của gói này dán cho gói khác hay bản khác."""
    return ("fc-fastcapture|%s|%s|%s" % (
        ".".join(str(x) for x in parse_version(version)), plat,
        sha256_hex.lower())).encode("utf-8")


def verify_signature(message, sig_b64, pubkey_b64=None):
    pub = pubkey_b64 if pubkey_b64 is not None else PUBKEY_B64
    if not pub:
        raise UpdateError("bản này chưa gắn khoá kiểm chữ ký nên không tự cài "
                          "được. Tải bản mới ở trang chủ.")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PublicKey)
        from cryptography.exceptions import InvalidSignature
    except Exception:
        raise UpdateError("thiếu thư viện kiểm chữ ký. Tải bản mới ở trang chủ.")
    try:
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(pub))
        key.verify(base64.b64decode(sig_b64), message)
    except (InvalidSignature, ValueError, TypeError):
        raise UpdateError("chữ ký của gói cập nhật không khớp nên app KHÔNG cài "
                          "(để bảo vệ máy bạn). Hãy báo cho Coach.")


# ─────────────────────────────────────────────────────────────────────────────
# Kiểm tra bản mới
# ─────────────────────────────────────────────────────────────────────────────
def _allowed_url(url):
    if url.startswith("https://"):
        return True
    # Chỉ cho http với máy chủ thử nghiệm trên chính máy này.
    return url.startswith("http://127.0.0.1") or url.startswith("http://localhost")


def manifest_url():
    """FC_UPDATE_URL ghi đè địa chỉ (để thử với máy chủ cục bộ)."""
    url = os.environ.get("FC_UPDATE_URL") or MANIFEST_URL
    if not _allowed_url(url):
        raise UpdateError("địa chỉ cập nhật không an toàn (phải là https).")
    return url


def _open(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise UpdateError("chưa thấy thông tin phiên bản trên máy chủ (bản "
                              "mới có thể đang được đăng). Thử lại sau ít phút.")
        raise UpdateError("máy chủ cập nhật trả lỗi %d. Thử lại sau." % e.code)
    except Exception as e:
        reason = getattr(e, "reason", e)
        if "timed out" in str(reason).lower():
            raise UpdateError("mạng chậm quá, hết thời gian chờ. Thử lại sau.")
        raise UpdateError("không kết nối được máy chủ cập nhật. Kiểm tra "
                          "Internet rồi thử lại.")


def check(timeout=20, url=None):
    """Trả dict thông tin bản mới, hoặc None nếu đang dùng bản mới nhất.

    dict: version, current, notes, date, url, sha256, signature, size, platform
    """
    plat = platform_key()
    if plat is None:
        return None
    with _open(url or manifest_url(), timeout) as r:
        raw = r.read(256 * 1024)
    try:
        data = json.loads(raw.decode("utf-8"))
        version = str(data["version"])
    except Exception:
        raise UpdateError("thông tin phiên bản trên máy chủ bị sai định dạng. "
                          "Hãy báo cho Coach.")
    if not is_newer(version):
        return None
    entry = (data.get("platforms") or {}).get(plat)
    if not entry or not entry.get("url"):
        raise UpdateError("bản %s chưa có cho loại máy này (%s)." % (version, plat))
    if not _allowed_url(entry["url"]):
        raise UpdateError("địa chỉ tải gói không an toàn (phải là https).")
    return {
        "version": version,
        "current": theme.APP_VERSION,
        "notes": str(data.get("notes") or "").strip(),
        "date": str(data.get("pub_date") or "")[:10],
        "url": entry["url"],
        "sha256": str(entry.get("sha256") or "").lower(),
        "signature": str(entry.get("signature") or ""),
        "size": int(entry.get("size") or 0),
        "platform": plat,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Tải + kiểm
# ─────────────────────────────────────────────────────────────────────────────
def download(info, progress=None, cancelled=None, timeout=60, pubkey_b64=None):
    """Tải gói về thư mục tạm, kiểm SHA-256 và chữ ký. Trả đường dẫn tệp.

    progress(done_bytes, total_bytes); cancelled() → True để dừng.
    """
    # Kiểm chữ ký của THÔNG ĐIỆP trước khi tải: sai thì khỏi tốn mạng.
    msg = signed_message(info["version"], info["platform"], info["sha256"])
    verify_signature(msg, info["signature"], pubkey_b64)

    work = tempfile.mkdtemp(prefix="fc-update-")
    name = os.path.basename(info["url"].split("?")[0]) or "goi-cap-nhat"
    dest = os.path.join(work, name)
    h = hashlib.sha256()
    done = 0
    with _open(info["url"], timeout) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or info.get("size") or 0)
        while True:
            if cancelled and cancelled():
                raise UpdateError("đã huỷ tải.")
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    if h.hexdigest() != info["sha256"]:
        raise UpdateError("gói tải về bị hỏng hoặc khác gói đã ký nên app KHÔNG "
                          "cài. Thử lại sau.")
    return dest


# ─────────────────────────────────────────────────────────────────────────────
# Cài đè + mở lại
# ─────────────────────────────────────────────────────────────────────────────
def can_self_install():
    """Chỉ bản đã đóng gói (PyInstaller) mới tự cài được."""
    return bool(getattr(sys, "frozen", False))


def current_app_bundle():
    """macOS: …/FC-FastCapture.app của tiến trình đang chạy, hoặc None."""
    exe = os.path.abspath(sys.executable)
    marker = ".app" + os.sep + "Contents" + os.sep
    i = exe.find(marker)
    return exe[:i + 4] if i >= 0 else None


def _q(s):
    """Bọc một đường dẫn cho bash (đường dẫn có dấu cách, tiếng Việt)."""
    return "'" + str(s).replace("'", "'\"'\"'") + "'"


def _install_mac(pkg):
    target = current_app_bundle()
    if not target:
        raise UpdateError("không tìm thấy app đang chạy để thay.")
    parent = os.path.dirname(target)
    if not os.access(parent, os.W_OK):
        raise UpdateError("không có quyền thay app ở chỗ đang cài. Kéo "
                          "FC-FastCapture vào thư mục Applications, mở lại "
                          "rồi thử lại.")
    work = os.path.dirname(pkg)
    out = os.path.join(work, "giai-nen")
    os.makedirs(out, exist_ok=True)
    r = subprocess.run(["/usr/bin/ditto", "-x", "-k", pkg, out],
                       capture_output=True)
    if r.returncode != 0:
        raise UpdateError("không giải nén được gói cập nhật.")
    apps = [n for n in os.listdir(out) if n.endswith(".app")]
    if len(apps) != 1:
        raise UpdateError("gói cập nhật không đúng khuôn (thiếu .app).")
    new_app = os.path.join(out, apps[0])
    script = os.path.join(work, "cai-dat.sh")
    bak = target + ".cu"
    with open(script, "w", encoding="utf-8") as f:
        f.write("""#!/bin/bash
# FC-FastCapture: chờ app thoát → đổi bản → mở lại. Lỗi thì trả bản cũ.
PID=%(pid)d
for i in $(seq 1 100); do kill -0 $PID 2>/dev/null || break; sleep 0.2; done
rm -rf %(bak)s
if mv %(target)s %(bak)s && mv %(new)s %(target)s; then
  /usr/bin/xattr -dr com.apple.quarantine %(target)s 2>/dev/null
  rm -rf %(bak)s
else
  [ -d %(bak)s ] && [ ! -d %(target)s ] && mv %(bak)s %(target)s
fi
/usr/bin/open %(target)s
rm -rf %(work)s
""" % {"pid": os.getpid(), "bak": _q(bak), "target": _q(target),
       "new": _q(new_app), "work": _q(work)})
    subprocess.Popen(["/bin/bash", script], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _install_win(pkg):
    target = None
    try:
        import winsetup
        target = winsetup.installed_exe()
    except Exception:
        target = None
    target = target or os.path.abspath(sys.executable)
    work = os.path.dirname(pkg)
    script = os.path.join(work, "cai-dat.cmd")
    with open(script, "w", encoding="utf-8") as f:
        f.write("""@echo off
chcp 65001 >nul
set N=0
:cho
tasklist /FI "PID eq %(pid)d" 2>nul | find "%(pid)d" >nul
if not errorlevel 1 (
  set /a N+=1
  if %%N%% LSS 100 ( timeout /t 1 /nobreak >nul & goto cho )
)
set M=0
:chep
copy /Y "%(new)s" "%(target)s" >nul
if errorlevel 1 (
  set /a M+=1
  if %%M%% LSS 15 ( timeout /t 1 /nobreak >nul & goto chep )
)
start "" "%(target)s"
""" % {"pid": os.getpid(), "new": pkg, "target": target})
    flags = 0x00000008 | 0x00000200 | 0x08000000   # DETACHED | NEW_GROUP | NO_WINDOW
    subprocess.Popen(["cmd.exe", "/c", script], creationflags=flags,
                     close_fds=True)


def install_and_restart(pkg):
    """Chuẩn bị cài đè. Sau khi hàm trả về, app PHẢI thoát ngay (script đang
    chờ tiến trình này kết thúc rồi mới đổi bản và mở lại)."""
    if not can_self_install():
        raise UpdateError("đang chạy từ mã nguồn (bản dev) nên không tự cài.")
    if _IS_MAC:
        _install_mac(pkg)
    elif _IS_WIN:
        _install_win(pkg)
    else:
        raise UpdateError("máy này chưa hỗ trợ tự cập nhật.")


def cleanup(pkg):
    try:
        shutil.rmtree(os.path.dirname(pkg), ignore_errors=True)
    except Exception:
        pass
