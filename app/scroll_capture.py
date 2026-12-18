"""
scroll_capture.py — Mode 8 "Chụp cuộn" v2 (v1.6): CHỌN CỬA SỔ + TỰ ĐỘNG CUỘN.

Luồng: người dùng chọn CỬA SỔ (picker như Mode 4) → spotlight (cửa sổ sáng,
xung quanh mờ, click-through) → app TỰ cuộn xuống đều đặn bằng scroll-event
tổng hợp (pixel-unit, không phụ thuộc con lăn) + chụp nội dung cửa sổ mỗi nhịp
(`capture.capture_window` — không dính overlay) → DỪNG khi:
  • người dùng **bấm chuột trái** (event-tap nuốt luôn cú click), hoặc
  • **hết trang** (nhiều nhịp liền không thấy chuyển động), hoặc
  • đạt trần khung an toàn (chống cuộn vô tận).
Xong: `stitch.stitch_scroll` (tự dò dải cuộn, loại thanh dính) → `on_done(img,
region)` để main mở Mode 2. Không còn nút Bắt đầu/Dừng.

macOS: Quartz (scroll event + mouse tap — quyền Accessibility app đã có).
Windows: ctypes SendInput + WH_MOUSE_LL (best-effort; test lúc ship theo quy trình).
"""
from __future__ import annotations

import sys

from PyQt6 import QtCore, QtGui, QtWidgets

import capture
import stitch
import theme

TICK_MS = 280          # nhịp: chụp 1 khung rồi cuộn 1 nấc
SCROLL_PX = 140        # px cuộn mỗi nhịp (đều, không momentum)
DUP_EPS = 1.2          # SAD dưới ngưỡng → khung trùng (không chuyển động)
STAGNANT_STOP = 4      # N nhịp liền không chuyển động → coi như hết trang
MAX_FRAMES = 400       # trần an toàn (~2 phút cuộn) chống vòng lặp vô tận
CLICK_TAP_DELAY_MS = 600   # đợi qua cú click CHỌN cửa sổ rồi mới bắt click-dừng

_IS_MAC = sys.platform == "darwin"


def _sig(pil):
    import numpy as np
    return stitch._gray_sig(np.asarray(pil.convert("RGB")))


# Độ mờ vùng xung quanh khi đang ghi (spotlight cửa sổ).
_FRAME_DIM = QtGui.QColor(0, 0, 0, 110)
_FRAME_ACCENT = QtGui.QColor("#C96028")


class CaptureFrameOverlay(QtWidgets.QWidget):
    """Phủ toàn màn: mờ mọi nơi TRỪ cửa sổ đích (sáng rõ) + viền cam NGOÀI vùng.
    Click-through hoàn toàn — scroll event tổng hợp đi xuyên qua nó."""

    def __init__(self, region, parent=None):
        super().__init__(parent)
        self.region = region                  # (x, y, w, h) global logical
        # WindowTransparentForInput là flag CỬA SỔ (NSWindow.ignoresMouseEvents)
        # — thiếu nó thì WA_TransparentForMouseEvents chỉ áp trong Qt, còn
        # NSWindow vẫn NUỐT scroll-event tổng hợp → auto-scroll không tới app đích.
        self.setWindowFlags(QtCore.Qt.WindowType.FramelessWindowHint |
                            QtCore.Qt.WindowType.WindowStaysOnTopHint |
                            QtCore.Qt.WindowType.Tool |
                            QtCore.Qt.WindowType.WindowTransparentForInput |
                            QtCore.Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        g = QtGui.QGuiApplication.primaryScreen().geometry()
        for s in QtGui.QGuiApplication.screens():
            if s.geometry().contains(region[0] + region[2] // 2,
                                     region[1] + region[3] // 2):
                g = s.geometry()
                break
        self._screen_geo = g
        self.setGeometry(g)

    def paintEvent(self, _e):
        g = self._screen_geo
        x, y, w, h = self.region
        rx, ry = x - g.x(), y - g.y()
        full = self.rect()
        sel = QtCore.QRect(rx, ry, w, h).intersected(full)
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.fillRect(QtCore.QRect(full.left(), full.top(), full.width(),
                                sel.top() - full.top()), _FRAME_DIM)
        p.fillRect(QtCore.QRect(full.left(), sel.bottom() + 1, full.width(),
                                full.bottom() - sel.bottom()), _FRAME_DIM)
        p.fillRect(QtCore.QRect(full.left(), sel.top(),
                                sel.left() - full.left(), sel.height()), _FRAME_DIM)
        p.fillRect(QtCore.QRect(sel.right() + 1, sel.top(),
                                full.right() - sel.right(), sel.height()), _FRAME_DIM)
        pen = QtGui.QPen(_FRAME_ACCENT)
        pen.setWidth(2)
        p.setPen(pen)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawRect(QtCore.QRectF(sel.x() - 1.5, sel.y() - 1.5,
                                 sel.width() + 3, sel.height() + 3))
        p.end()


class _HintChip(QtWidgets.QWidget):
    """Nhãn nhỏ click-through: '▼ đang cuộn · N khung · click chuột để dừng'."""

    def __init__(self, region):
        super().__init__()
        self.setWindowFlags(QtCore.Qt.WindowType.FramelessWindowHint |
                            QtCore.Qt.WindowType.WindowStaysOnTopHint |
                            QtCore.Qt.WindowType.Tool |
                            QtCore.Qt.WindowType.WindowTransparentForInput |
                            QtCore.Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        lay = QtWidgets.QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 14, 8)
        self.lbl = QtWidgets.QLabel("▼ đang cuộn · 0 khung · click chuột để dừng")
        lay.addWidget(self.lbl)
        self.setStyleSheet(
            "QWidget{background:%s;border:1px solid %s;border-radius:8px}"
            "QLabel{color:%s;font-size:12px;font-weight:600;border:0}"
            % (theme.PANEL, theme.PANEL_BORDER, theme.TEXT_PRIMARY))
        x, y, w, h = region
        g = QtGui.QGuiApplication.primaryScreen().geometry()
        self.adjustSize()
        ch = max(36, self.sizeHint().height())
        py = y + h + 8 if y + h + 8 + ch <= g.bottom() else max(g.top(), y - 8 - ch)
        self.move(int(x), int(py))

    def set_count(self, n):
        self.lbl.setText("▼ đang cuộn · %d khung · click chuột để dừng" % n)
        self.adjustSize()


class AutoScrollRecorder(QtCore.QObject):
    """Tự cuộn + tự chụp cửa sổ đích; dừng bằng click trái / hết trang."""

    def __init__(self, win_id, region, on_done, parent=None):
        super().__init__(parent)
        self.win_id = win_id                  # CGWindowID (None → chụp vùng)
        self.region = region                  # (x, y, w, h) logical global
        self._on_done = on_done
        self.frames = []
        self.last_sig = None
        self._stagnant = 0
        self._finished = False
        self._tap = None
        self._tap_src = None
        # Chế độ VÙNG (win_id=None): vùng là lựa chọn CHỦ ĐỘNG của người dùng →
        # không tự thu spotlight + ghép chỉ cắt hàng dính (giữ nguyên bề rộng).
        self._band_shown = win_id is None

        self.overlay = CaptureFrameOverlay(region)
        self.chip = _HintChip(region)
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)

    # ── lifecycle ────────────────────────────────────────────────────────
    def start(self):
        self.overlay.show()
        self.chip.show()
        self.timer.start()
        self._tick()                          # khung đầu ngay lập tức
        # Bắt click-dừng SAU một nhịp — cú click chọn cửa sổ không được tính.
        QtCore.QTimer.singleShot(CLICK_TAP_DELAY_MS, self._install_click_tap)

    # ── mỗi nhịp: chụp → kiểm chuyển động → cuộn tiếp ────────────────────
    def _tick(self):
        import numpy as np
        shot = None
        try:
            x, y, w, h = self.region
            if self.win_id:
                shot = capture.capture_window(self.win_id, w, h, self.region)
            if shot is None or shot.image is None:
                shot = capture.capture_region(x, y, w, h)
        except Exception:
            shot = None
        if shot is not None and shot.image is not None:
            img = shot.image.convert("RGB")
            sig = _sig(img)
            if self.last_sig is not None and self.last_sig.shape == sig.shape \
                    and float(np.abs(self.last_sig - sig).mean()) < DUP_EPS:
                self._stagnant += 1
                if self._stagnant >= STAGNANT_STOP:
                    self.stop()               # hết trang → tự dừng
                    return
            else:
                self._stagnant = 0
                self.frames.append(img)
                self.last_sig = sig
                self.chip.set_count(len(self.frames))
                if not self._band_shown and len(self.frames) == 4:
                    self._refine_spotlight()  # thu spotlight về đúng vùng cuộn
        if len(self.frames) >= MAX_FRAMES:
            self.stop()
            return
        self._post_scroll()

    def _refine_spotlight(self):
        """Sau vài khung đầu, dò hình chữ nhật THỰC SỰ cuộn (loại sidebar/header
        — ví dụ cửa sổ Claude chỉ còn khung chat) rồi thu spotlight về đó, để
        người dùng thấy đúng phần sẽ vào ảnh. Ảnh cuối cũng crop đúng vùng này
        (stitch_scroll dò lại trên TOÀN BỘ khung)."""
        try:
            import numpy as np
            arrs = [np.asarray(f) for f in self.frames[-4:]]
            x0, y0, x1, y1 = stitch.detect_scroll_rect(arrs)
            fh, fw = arrs[0].shape[:2]
            if (x1 - x0) < fw * 0.15 or (y1 - y0) < fh * 0.15:
                return                        # band không thuyết phục → giữ nguyên
            # map pixel vật lý (retina) → toạ độ logical màn hình
            rx, ry, rw, rh = self.region
            sx, sy = fw / float(rw), fh / float(rh)
            band = (int(rx + x0 / sx), int(ry + y0 / sy),
                    int((x1 - x0) / sx), int((y1 - y0) / sy))
            self._band_shown = True
            self.overlay.region = band
            self.overlay.update()             # vẽ lại spotlight quanh vùng cuộn
        except Exception:
            pass

    # ── scroll tổng hợp (đều, không phụ thuộc con lăn) ───────────────────
    def _post_scroll(self):
        x, y, w, h = self.region
        cx, cy = x + w / 2.0, y + h / 2.0
        try:
            if _IS_MAC:
                import Quartz
                ev = Quartz.CGEventCreateScrollWheelEvent(
                    None, Quartz.kCGScrollEventUnitPixel, 1, -SCROLL_PX)
                Quartz.CGEventSetLocation(ev, Quartz.CGPointMake(cx, cy))
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
            else:                             # Windows: wheel qua SendInput
                import ctypes
                ctypes.windll.user32.SetCursorPos(int(cx), int(cy))
                ctypes.windll.user32.mouse_event(0x0800, 0, 0, -120, 0)
        except Exception:
            pass

    # ── click trái để dừng (nuốt cú click) ───────────────────────────────
    def _install_click_tap(self):
        if self._finished:
            return
        if not _IS_MAC:
            return                            # Win: dừng bằng hết-trang (v2-win lúc ship)
        try:
            import Quartz

            def _cb(_proxy, etype, event, _refcon):
                if etype == Quartz.kCGEventLeftMouseDown:
                    QtCore.QTimer.singleShot(0, self.stop)
                    return None               # NUỐT click — không lọt vào app dưới
                if etype in (Quartz.kCGEventTapDisabledByTimeout,
                             Quartz.kCGEventTapDisabledByUserInput):
                    try:
                        Quartz.CGEventTapEnable(self._tap, True)
                    except Exception:
                        pass
                return event

            mask = Quartz.CGEventMaskBit(Quartz.kCGEventLeftMouseDown)
            self._tap = Quartz.CGEventTapCreate(
                Quartz.kCGSessionEventTap, Quartz.kCGHeadInsertEventTap,
                Quartz.kCGEventTapOptionDefault, mask, _cb, None)
            if self._tap:
                self._tap_src = Quartz.CFMachPortCreateRunLoopSource(
                    None, self._tap, 0)
                Quartz.CFRunLoopAddSource(Quartz.CFRunLoopGetMain(),
                                          self._tap_src,
                                          Quartz.kCFRunLoopCommonModes)
                Quartz.CGEventTapEnable(self._tap, True)
        except Exception:
            self._tap = None                  # không tap được → vẫn còn hết-trang

    def _remove_click_tap(self):
        if not _IS_MAC:
            return
        try:
            import Quartz
            if self._tap is not None:
                Quartz.CGEventTapEnable(self._tap, False)
            if self._tap_src is not None:
                Quartz.CFRunLoopRemoveSource(Quartz.CFRunLoopGetMain(),
                                             self._tap_src,
                                             Quartz.kCFRunLoopCommonModes)
        except Exception:
            pass
        self._tap = None
        self._tap_src = None

    # ── kết thúc ─────────────────────────────────────────────────────────
    def stop(self):
        if self._finished:
            return
        self._finished = True
        self.timer.stop()
        self._remove_click_tap()
        try:
            self.overlay.close()
            self.chip.close()
        except Exception:
            pass
        out = None
        if len(self.frames) >= 2:
            try:
                axes = "rows" if self.win_id is None else "both"
                out, _report, _band = stitch.stitch_scroll(self.frames, axes=axes)
            except Exception:
                out = None
        elif len(self.frames) == 1:
            out = self.frames[0]              # không cuộn được → ít nhất 1 khung
        try:
            self._on_done(out, self.region)
        finally:
            self.frames = []
