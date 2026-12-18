#!/usr/bin/env python3
"""
phat-hanh-cap-nhat.py — Ký gói và sinh latest.json cho tính năng cập nhật
trong app (updater.py). Chạy trên máy phát hành (máy Coach), KHÔNG chạy trên CI.

Một lần duy nhất, tạo khoá ký:
    python3 phat-hanh-cap-nhat.py tao-khoa
    → ghi ~/.fc-fastcapture/updater-key.pem (quyền 600, SAO LƯU file này)
    → in khoá công khai: dán vào PUBKEY_B64 trong updater.py rồi build.
    Mất khoá riêng = các bản đã cài không nhận cập nhật nữa (phải cài tay).

Mỗi lần phát hành vX.Y.Z (sau khi build xong cả 3 gói):
    python3 phat-hanh-cap-nhat.py ky --version 1.7.0 \\
        --notes "Giao diện sáng 10X. Cập nhật ngay trong app." \\
        --mac-arm dist/FC-FastCapture-mac-arm64.zip \\
        --mac-intel dist-intel/FC-FastCapture-mac-x86_64.zip \\
        --win FC-FastCapture-Windows.exe
    → dist/latest.json. Đính latest.json + 3 gói vào release vX.Y.Z (đặt Latest).
    Tên gói trên release phải đúng tên tệp đã ký (url trong latest.json).

Gói thiếu loại máy nào thì máy đó chỉ thấy "bản mới chưa có cho loại máy này".
"""
import argparse
import base64
import datetime
import hashlib
import json
import os
import sys

KEY_PATH = os.path.expanduser("~/.fc-fastcapture/updater-key.pem")
REPO_DL = "https://github.com/thanghuyenduc10x/fc-fastcapture/releases/download"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _crypto():
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey)
        return serialization, Ed25519PrivateKey
    except ImportError:
        sys.exit("Thiếu thư viện: pip install cryptography (hoặc chạy bằng .venv/bin/python)")


def pub_b64(priv):
    serialization, _ = _crypto()
    raw = priv.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def tao_khoa(args):
    serialization, Ed25519PrivateKey = _crypto()
    if os.path.exists(KEY_PATH) and not args.ghi_de:
        sys.exit("Đã có khoá ở %s. Không ghi đè (thêm --ghi-de nếu thật sự muốn)." % KEY_PATH)
    os.makedirs(os.path.dirname(KEY_PATH), mode=0o700, exist_ok=True)
    priv = Ed25519PrivateKey.generate()
    pem = priv.private_bytes(serialization.Encoding.PEM,
                             serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())
    fd = os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(pem)
    print("✓ Khoá riêng: %s (quyền 600). SAO LƯU file này." % KEY_PATH)
    print("Khoá công khai (dán vào PUBKEY_B64 trong updater.py):")
    print(pub_b64(priv))


def load_key():
    serialization, _ = _crypto()
    if not os.path.exists(KEY_PATH):
        sys.exit("Chưa có khoá ký. Chạy: python3 phat-hanh-cap-nhat.py tao-khoa")
    with open(KEY_PATH, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def ky(args):
    import updater  # signed_message: một chỗ định nghĩa chuỗi được ký
    priv = load_key()
    pub = pub_b64(priv)
    if updater.PUBKEY_B64 and updater.PUBKEY_B64 != pub:
        sys.exit("Khoá riêng KHÔNG khớp PUBKEY_B64 trong updater.py. Dừng.")
    if not updater.PUBKEY_B64:
        print("⚠ updater.py chưa có PUBKEY_B64: bản build này sẽ không tự cài được.")
    version = ".".join(str(x) for x in updater.parse_version(args.version))
    tag = "v" + (args.tag or args.version).lstrip("vV")
    plats = {}
    for plat, path in (("darwin-aarch64", args.mac_arm),
                       ("darwin-x86_64", args.mac_intel),
                       ("windows-x86_64", args.win)):
        if not path:
            continue
        if not os.path.isfile(path):
            sys.exit("Không thấy gói %s: %s" % (plat, path))
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        sha = h.hexdigest()
        sig = priv.sign(updater.signed_message(version, plat, sha))
        # Tự kiểm ngay bằng đúng hàm app dùng.
        updater.verify_signature(updater.signed_message(version, plat, sha),
                                 base64.b64encode(sig).decode(), pub)
        plats[plat] = {
            "url": "%s/%s/%s" % (args.base_url or REPO_DL, tag,
                                  os.path.basename(path)),
            "sha256": sha,
            "size": os.path.getsize(path),
            "signature": base64.b64encode(sig).decode(),
        }
        print("✓ %-15s %s  %s" % (plat, os.path.basename(path), sha[:12]))
    if not plats:
        sys.exit("Chưa đưa gói nào (--mac-arm / --mac-intel / --win).")
    notes = args.notes or ""
    if args.notes_file:
        with open(args.notes_file, encoding="utf-8") as f:
            notes = f.read().strip()
    out = {
        "version": version,
        "notes": notes,
        "pub_date": datetime.datetime.now(datetime.timezone.utc)
                    .replace(microsecond=0).isoformat(),
        "platforms": plats,
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("✓ %s (bản %s, %d loại máy)" % (args.out, version, len(plats)))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True)
    k = sub.add_parser("tao-khoa", help="tạo khoá ký (một lần)")
    k.add_argument("--ghi-de", action="store_true")
    k.set_defaults(fn=tao_khoa)
    s = sub.add_parser("ky", help="ký gói + sinh latest.json")
    s.add_argument("--version", required=True)
    s.add_argument("--tag", help="tên tag release (mặc định v<version>)")
    s.add_argument("--notes")
    s.add_argument("--notes-file")
    s.add_argument("--mac-arm")
    s.add_argument("--mac-intel")
    s.add_argument("--win")
    s.add_argument("--base-url", help="đổi gốc URL tải (thử với máy chủ cục bộ)")
    s.add_argument("--out", default="dist/latest.json")
    s.set_defaults(fn=ky)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
