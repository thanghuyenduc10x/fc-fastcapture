#!/usr/bin/env bash
# FC-FastCapture — smoke-test each block. Clear PASS/FAIL per check.
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
VENV=".venv"
if [ -d "$VENV" ]; then
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
fi

# Run UI tests headless so no windows actually appear.
export QT_QPA_PLATFORM=offscreen

python - <<'PYEOF'
import importlib, os, sys, traceback

PASS, FAIL = 0, 0
def check(name, fn):
    global PASS, FAIL
    try:
        fn()
        print("  \033[92m✓ PASS\033[0m  %s" % name)
        PASS += 1
    except Exception as e:
        print("  \033[91m✕ FAIL\033[0m  %s  →  %s" % (name, e))
        traceback.print_exc()
        FAIL += 1

# Construct the QApplication FIRST so any QFontDatabase / QSS / widget call is
# safe (accessing QFontDatabase before a QGuiApplication is an uncatchable
# qFatal/SIGABRT). One app instance is shared by every block below.
from PyQt6 import QtWidgets
app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

print("\n══ BLOCK 1 · theme + config + import ══")

def t_compile():
    import py_compile, glob
    for f in sorted(glob.glob("*.py")):
        py_compile.compile(f, doraise=True)
check("Tất cả .py biên dịch (py_compile)", t_compile)

def t_theme():
    import theme
    assert theme.ACCENT == "#a84f20"                 # 10X accent (fixed)
    assert theme.BG == "#faf8f4"                     # 10X cream page (light only)
    import os
    fonts = os.listdir(os.path.join("assets", "fonts"))
    assert any(x.startswith("Fraunces") for x in fonts)
    assert any(x.startswith("BeVietnamPro") for x in fonts)
    assert theme.BG.startswith("#") and len(theme.BG) == 7
    assert theme.PANEL.startswith("#") and len(theme.PANEL) == 7
    assert "LifeOS" in theme.SIGNATURE and "Thắng Huyền Đức" in theme.SIGNATURE
    assert isinstance(theme.app_qss(), str) and len(theme.app_qss()) > 100
check("theme: hằng số brand + QSS", t_theme)

def t_config():
    import importlib, config
    importlib.reload(config)
    c = config.Config(path="/tmp/_fc_test_cfg.json")
    c.set("locked_width", 1234)
    c.set_remembered_size(640, 480)
    c.set_save_dir("/tmp/fc_save_test", remember=True)
    d = config.Config(path="/tmp/_fc_test_cfg.json")
    assert d.get("locked_width") == 1234
    assert d.remembered_size() == (640, 480)
    assert d.remember_folder() is True
    os.remove("/tmp/_fc_test_cfg.json")
check("config: ghi/đọc round-trip", t_config)

import theme; theme.load_fonts()

print("\n══ BLOCK 2 · overlay + editor ══")
def t_overlay():
    from overlay import SelectionOverlay
    for m, kw in (("free", {}), ("preset", {"initial_size": (400, 300)}),
                  ("locked", {"locked_size": (200, 200)}),
                  ("window", {"windows": []})):
        ov = SelectionOverlay(mode=m, **kw); ov  # constructs cleanly
check("overlay: 4 chế độ khởi tạo", t_overlay)

def t_editor():
    from PyQt6 import QtGui
    from editor import EditorWindow
    pm = QtGui.QPixmap(300, 200); pm.fill(QtGui.QColor("#222244"))
    ed = EditorWindow(pm, mode_label="MODE 2", scale=1.0,
                      on_copy=lambda q: None, on_save=lambda q: True)
    img = ed.flattened()
    assert img.width() >= 1 and img.height() >= 1
check("editor: dựng + flattened() ra QImage", t_editor)

print("\n══ BLOCK 3/4 · settings + notify ══")
def t_settings():
    import config
    from settings import SettingsWindow
    SettingsWindow(config.Config(path="/tmp/_fc_s.json"))
    if os.path.exists("/tmp/_fc_s.json"): os.remove("/tmp/_fc_s.json")
check("settings: dựng cửa sổ", t_settings)

def t_notify():
    import notify
    notify.show_toast("FC_test.png")
check("notify: toast", t_notify)

print("\n══ BLOCK 5 · floating bar ══")
def t_bar():
    from floatingbar import FloatingBar
    b = FloatingBar()
    assert hasattr(b, "modeTriggered") and hasattr(b, "hideRequested")
check("floatingbar: dựng + tín hiệu", t_bar)

print("\n══ BLOCK 6 · window detection ══")
def t_windows():
    import windows
    w = windows.list_windows()
    assert isinstance(w, list)
check("windows: list_windows() trả list", t_windows)

print("\n══ BLOCK 7 · capture + recorder ══")
def t_capture():
    import capture
    g = capture.virtual_geometry()
    assert len(g) == 4
    s = capture.primary_scale(); assert s >= 1.0
check("capture: geometry + scale", t_capture)

def t_recorder():
    from recorder import GifRecorder, StopButton, GifResultWindow
    GifRecorder(0, 0, 100, 100, fps=10)
    StopButton((0, 0, 100, 100))
check("recorder: dựng GifRecorder + StopButton", t_recorder)

print("\n══ BLOCK 8 · autolaunch ══")
def t_autolaunch():
    import autolaunch
    assert isinstance(autolaunch.is_enabled(), bool)
    assert isinstance(autolaunch.current_launch_command(), list)
check("autolaunch: API", t_autolaunch)

print("\n══ BLOCK 9 · DPI Windows (lõi thuần · bug Vivobook) ══")
def t_dpi():
    import capture
    M = capture.map_logical_to_physical
    lap125 = [{"x": 0, "y": 0, "w": 1536, "h": 864, "dpr": 1.25}]
    m = [{"left": 0, "top": 0, "width": 1920, "height": 1080}]
    assert M((100, 100, 200, 150), lap125, m) == (125, 125, 250, 188, 1.25)
    lap100 = [{"x": 0, "y": 0, "w": 1920, "h": 1080, "dpr": 1.0}]
    assert M((10, 20, 30, 40), lap100, m) == (10, 20, 30, 40, 1.0)
check("DPI: map_logical_to_physical @125% + @100%", t_dpi)

print("\n══ BLOCK 10 · Mode 6 (tự lưu) + GIF downscale ══")
def t_mode6_config():
    import config, json, tempfile
    # hotkey mode6 có mặt trong DEFAULTS
    assert config._DEFAULT_HOTKEYS.get("mode6") in ("<cmd>+6", "<ctrl>+<alt>+6")
    # deep-merge bơm mode6 vào config CŨ trên đĩa (không cần migration)
    tmp = tempfile.mktemp(suffix=".json")
    json.dump({"hotkeys": {"mode1": "<cmd>+1"}}, open(tmp, "w"))
    c = config.Config(path=tmp)
    assert c.hotkey("mode6") == config._DEFAULT_HOTKEYS["mode6"]
    # mode6_dir round-trip + normpath (bỏ separator cuối) + không đụng save_dir
    assert c.mode6_dir() == ""
    c.set_mode6_dir("/tmp/fc_m6/")
    d = config.Config(path=tmp)
    assert d.mode6_dir() == "/tmp/fc_m6"
    assert d.get("save_dir") == config.DEFAULT_SAVE_DIR
    os.remove(tmp)
check("config: mode6 hotkey deep-merge + mode6_dir round-trip", t_mode6_config)

def t_unique_path():
    import capture
    taken = {os.path.join("/d", "a.png"), os.path.join("/d", "a-1.png")}
    assert capture.unique_path("/d", "a", ".png",
                               exists=lambda p: False).endswith("a.png")
    assert capture.unique_path("/d", "a", ".png",
                               exists=lambda p: p in taken).endswith("a-2.png")
check("unique_path: hậu tố -1/-2 khi trùng tên cùng giây", t_unique_path)

def t_gif_downscale():
    # Frame quá cap phải được thu nhỏ NGAY lúc quay (fix "app ăn RAM") và
    # export không thu nhỏ lần 2 (factor = 1.0 khi frame đã <= cap).
    from PIL import Image
    import recorder
    f = Image.new("RGB", (2400, 1600))
    try:
        rs = Image.Resampling.LANCZOS
    except AttributeError:
        rs = Image.LANCZOS
    f.thumbnail((recorder._MAX_LONG_SIDE, recorder._MAX_LONG_SIDE), rs)
    assert max(f.size) == recorder._MAX_LONG_SIDE == 1000
    r = recorder.GifRecorder(0, 0, 100, 100, fps=10)
    assert r._downscale_factor(f) == 1.0   # đã nhỏ → export giữ nguyên
check("GIF: downscale lúc quay + export không resize lần 2", t_gif_downscale)

print("\n══ BLOCK 11 · Mode 7 (OCR OpenRouter) ══")
def t_ocr():
    import ocr, config, json
    from PIL import Image
    img = Image.new("RGB", (30, 12), (255, 255, 255))
    # payload đúng cấu trúc OpenRouter (text + image data-url)
    pl = ocr.build_payload(img, "google/gemini-2.5-flash-lite")
    assert pl["model"] == "google/gemini-2.5-flash-lite"
    c = pl["messages"][0]["content"]
    assert c[0]["type"] == "text" and c[1]["type"] == "image_url"
    assert c[1]["image_url"]["url"].startswith("data:image/png;base64,")
    # parse cả content=string lẫn content=list, giữ unicode tiếng Việt
    assert ocr.parse_response(json.dumps(
        {"choices": [{"message": {"content": "Cà phê\nsữa"}}]})) == "Cà phê\nsữa"
    assert ocr.parse_response(json.dumps(
        {"choices": [{"message": {"content": [{"type": "text",
         "text": "ăn"}]}}]})) == "ăn"
    # không key → OcrError (không gọi mạng)
    try:
        ocr.extract_text(img, "")
        assert False
    except ocr.OcrError:
        pass
    # config: hotkey mode7 + model mặc định + deep-merge vào config cũ
    assert config._DEFAULT_HOTKEYS.get("mode7") in ("<cmd>+7", "<ctrl>+<alt>+7")
    assert "openrouter_model" in config.DEFAULTS
check("OCR: payload + parse (VN) + no-key + config mode7", t_ocr)

print("\n══ BLOCK 12 · Mode 8 (Chụp cuộn · ghép) ══")
def t_stitch():
    import numpy as np, stitch, config
    from PIL import Image
    # ảnh cao có dải màu mốc mỗi 12px (hàng đặc trưng để dò overlap)
    H, W = 1400, 300
    rng = np.random.default_rng(7)
    src = np.full((H, W, 3), 245, np.uint8)
    for y in range(0, H, 12):
        src[y:y + 4] = rng.integers(40, 200, 3)
    # mô phỏng cuộn: viewport 400, bước 130 (overlap ~68%)
    vp, step = 400, 130
    frames, ys, y = [], [], 0
    while True:
        frames.append(Image.fromarray(src[y:y + vp]))
        ys.append(y)
        if y + vp >= H:
            break
        y = min(y + step, H - vp)
    out, _rep = stitch.stitch_frames(frames)
    exp = ys[-1] + vp
    assert abs(out.height - exp) <= 2, (out.height, exp)   # tái tạo đúng chiều cao
    o = np.asarray(out).astype(np.int16)[:exp]
    s = src.astype(np.int16)[:exp]
    assert float(np.abs(o - s).mean()) < 1.0               # căn hàng chuẩn xác
    # dedup/stagnation ĐÚNG TẦNG (recorder so chữ-ký): khung y hệt → diff <
    # DUP_EPS (hết trang → tự dừng); khung đã cuộn → diff lớn (ghi tiếp).
    import scroll_capture as sc
    d_same = float(np.abs(sc._sig(frames[0]) - sc._sig(frames[0])).mean())
    d_diff = float(np.abs(sc._sig(frames[0]) - sc._sig(frames[1])).mean())
    assert d_same < sc.DUP_EPS <= d_diff, (d_same, sc.DUP_EPS, d_diff)
    # motion-rect 2D: dán header 40px + footer 30px DÍNH + SIDEBAR trái 60px
    # tĩnh (ca "cửa sổ Claude") → detect đúng hình chữ nhật cuộn, ảnh ghép chỉ
    # còn khung chat (loại cả thanh ngang lẫn cột dọc).
    HDR, FTR, SBW = 40, 30, 60
    hdr = np.full((HDR, W + SBW, 3), 60, np.uint8); hdr[10:16, 20:150] = 220
    ftr = np.full((FTR, W + SBW, 3), 80, np.uint8)
    sbar = np.full((vp, SBW, 3), 45, np.uint8); sbar[::15, 8:52] = 190
    full = [Image.fromarray(np.vstack([hdr,
            np.hstack([sbar, np.asarray(f)]), ftr])) for f in frames]
    out3, _r3, (bx0, by0, bx1, by1) = stitch.stitch_scroll(full)
    assert abs(by0 - (HDR + 2)) <= 4 and abs(by1 - (HDR + vp - 2)) <= 4, (by0, by1)
    assert abs(bx0 - (SBW + 2)) <= 6 and abs(bx1 - (SBW + W - 2)) <= 6, (bx0, bx1)
    assert abs(out3.height - (exp - 4)) <= 4                # trọn nội dung cuộn
    assert abs(out3.width - (W - 4)) <= 6                   # sidebar bị loại
    # chế độ VÙNG tay (axes="rows"): giữ NGUYÊN bề rộng người dùng khoanh
    out4, _r4, _b4 = stitch.stitch_scroll(full, axes="rows")
    assert out4.width == W + SBW, out4.width
    # config: hotkey mode8 cả 2 nền
    assert config._DEFAULT_HOTKEYS.get("mode8") in ("<cmd>+8", "<ctrl>+<alt>+8")
check("Stitch: ghép + stagnation + motion-band loại thanh dính + config", t_stitch)

print("\n══ BLOCK 13 · Windows self-install (winsetup) ══")
def t_winsetup():
    import winsetup, autolaunch
    # Trên non-Windows: mọi hàm phải no-op an toàn (None), không nổ.
    assert winsetup.ensure_installed() is None
    assert winsetup.installed_exe() is None
    # _win_run_command không nổ khi import winsetup (nhánh mac dùng fallback).
    assert isinstance(autolaunch._win_run_command(), str)
    # Đường dẫn cài đặt đúng khuôn %LOCALAPPDATA%\Programs\FC-FastCapture.
    import os
    os.environ.setdefault("LOCALAPPDATA", "/tmp/_lad")
    d = winsetup._install_dir()
    assert d.endswith(os.path.join("Programs", "FC-FastCapture")), d
check("winsetup: no-op an toàn non-Win + install dir đúng khuôn", t_winsetup)

def t_updater():
    """Cập nhật trong app: khoá THỬ tạo tạm, máy chủ cục bộ 127.0.0.1."""
    import base64, hashlib, http.server, json, os, tempfile, threading
    import importlib, updater, theme
    importlib.reload(updater)
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    assert updater.parse_version("v1.7.0") == (1, 7, 0)
    assert updater.parse_version("1.6") == (1, 6, 0)
    assert updater.is_newer("1.10.0", "1.9.9") and not updater.is_newer("1.6.1", "1.6.1")
    assert updater.platform_key() in ("darwin-aarch64", "darwin-x86_64", "windows-x86_64")
    priv = Ed25519PrivateKey.generate()
    pub = base64.b64encode(priv.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
    root = tempfile.mkdtemp(prefix="fc-upd-test-")
    pkg = os.path.join(root, "goi.zip")
    with open(pkg, "wb") as f:
        f.write(os.urandom(300000))
    sha = hashlib.sha256(open(pkg, "rb").read()).hexdigest()
    plat = updater.platform_key()
    newv = "99.0.0"

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k):
            super().__init__(*a, directory=root, **k)
        def log_message(s, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]

    def manifest(version, sig_for=None):
        sig = priv.sign(updater.signed_message(sig_for or version, plat, sha))
        with open(os.path.join(root, "latest.json"), "w") as f:
            json.dump({"version": version, "notes": "Ghi chú thử",
                       "platforms": {plat: {"url": base + "/goi.zip", "sha256": sha,
                                            "size": 300000,
                                            "signature": base64.b64encode(sig).decode()}}}, f)
    try:
        os.environ["FC_UPDATE_URL"] = base + "/latest.json"
        manifest(theme.APP_VERSION)
        assert updater.check() is None                       # same version → nothing
        manifest(newv)
        info = updater.check()
        assert info and info["version"] == newv and info["notes"] == "Ghi chú thử"
        seen = []
        path = updater.download(info, progress=lambda d, t: seen.append(d), pubkey_b64=pub)
        assert open(path, "rb").read() == open(pkg, "rb").read() and seen[-1] == 300000
        updater.cleanup(path)
        # Chữ ký của bản khác → từ chối, không tải.
        manifest(newv, sig_for="98.0.0")
        try:
            updater.download(updater.check(), pubkey_b64=pub); assert False
        except updater.UpdateError as e:
            assert "chữ ký" in str(e)
        # Gói bị tráo sau khi ký → SHA lệch → từ chối.
        manifest(newv)
        info = updater.check()
        with open(pkg, "ab") as f:
            f.write(b"x")
        try:
            updater.download(info, pubkey_b64=pub); assert False
        except updater.UpdateError as e:
            assert "hỏng" in str(e)
        # Khoá khác → từ chối.
        other = base64.b64encode(Ed25519PrivateKey.generate().public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
        try:
            updater.download(info, pubkey_b64=other); assert False
        except updater.UpdateError:
            pass
        # http tới máy khác bị chặn.
        os.environ["FC_UPDATE_URL"] = "http://example.com/latest.json"
        try:
            updater.check(); assert False
        except updater.UpdateError as e:
            assert "https" in str(e)
        assert not updater.can_self_install()               # bản dev: không tự cài
    finally:
        os.environ.pop("FC_UPDATE_URL", None)
        srv.shutdown()
        import shutil; shutil.rmtree(root, ignore_errors=True)
check("Updater: check + tải + chữ ký + chặn gói tráo/khoá lạ/http", t_updater)

def t_update_ui():
    import update_ui
    info = {"version": "99.0.0", "current": "1.7.0", "notes": "Ghi chú", "date": "",
            "url": "https://x/y.zip", "sha256": "0" * 64, "signature": "", "size": 52428800,
            "platform": "darwin-aarch64"}
    w = update_ui.UpdateWindow(info)
    for st in ("available", "downloading", "installing"):
        w._show_state(st)
    w._show_state("error", "thử")
    w._start()                                   # bản dev → báo lỗi, không tải
    assert w._worker is None and "mã nguồn" in w.body.text()
    m = update_ui.UpdateManager(quit_cb=lambda: None)
    m._on_checked(None, "")
    assert m.pending is None
check("Updater UI: thẻ cập nhật 4 trạng thái + manager", t_update_ui)

print("\n════════════════════════════════════")
print("  KẾT QUẢ:  \033[92m%d PASS\033[0m · \033[91m%d FAIL\033[0m" % (PASS, FAIL))
print("════════════════════════════════════")
sys.exit(1 if FAIL else 0)
PYEOF
RC=$?
echo ""
[ $RC -eq 0 ] && echo "✓ TẤT CẢ BLOCK PASS" || echo "✕ CÓ BLOCK FAIL (xem ở trên)"
exit $RC
