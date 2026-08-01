"""
spike_capture_frames.py — SPIKE (Lát 0): thu KHUNG THẬT để kiểm ghép trong điều
kiện đời thực (cuộn mượt sub-pixel, khử răng cưa font, nén). KHÔNG phải UI sản
phẩm — chỉ đủ để lấy dữ liệu rồi ghép thử.

Luồng:
  1. Hiện overlay chọn vùng (live) — khoanh đúng VÙNG TIN NHẮN (tránh header /
     thanh nhập cố định).
  2. Hiện control nhỏ [▶ Bắt đầu] đặt NGOÀI vùng chọn (không lọt vào ảnh).
  3. Bấm Bắt đầu → cứ ~250ms chụp vùng đó, tự bỏ khung TRÙNG (đứng yên).
     Anh CUỘN TAY xuống từ từ.
  4. Bấm [■ Dừng] → lưu khung ra /tmp/spike_frames/, GHÉP luôn bằng stitch.py,
     lưu /tmp/spike_real_stitch.png + in report.

Chạy:  cd app && .venv/bin/python spike_capture_frames.py
"""
from __future__ import annotations

import os
import sys

from PyQt6 import QtCore, QtGui, QtWidgets

import capture
import stitch
from overlay import SelectionOverlay

OUT_DIR = "/tmp/spike_frames"
STITCH_OUT = "/tmp/spike_real_stitch.png"
INTERVAL_MS = 250
DUP_EPS = 1.2          # SAD dưới ngưỡng này → coi khung trùng, bỏ


def _sig(pil):
    import numpy as np
    return stitch._gray_sig(np.asarray(pil.convert("RGB")))


class Recorder(QtWidgets.QWidget):
    def __init__(self, region):
        super().__init__()
        self.region = region                 # (x,y,w,h) logical
        self.frames = []
        self.last_sig = None
        self.recording = False
        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(INTERVAL_MS)
        self.timer.timeout.connect(self._tick)

        self.setWindowFlags(QtCore.Qt.WindowType.FramelessWindowHint |
                            QtCore.Qt.WindowType.WindowStaysOnTopHint |
                            QtCore.Qt.WindowType.Tool)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        lay = QtWidgets.QHBoxLayout(self)
        lay.setContentsMargins(12, 9, 12, 9)
        lay.setSpacing(10)
        self.btn = QtWidgets.QPushButton("▶  Bắt đầu")
        self.btn.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn.clicked.connect(self.toggle)
        self.lbl = QtWidgets.QLabel("0 khung")
        for w in (self.btn, self.lbl):
            lay.addWidget(w)
        self.setStyleSheet(
            "QWidget{background:#12123A;border:1px solid #C96028;border-radius:12px}"
            "QPushButton{background:#C96028;color:#fff;border:0;border-radius:8px;"
            "padding:8px 16px;font-weight:700;font-size:14px}"
            "QLabel{color:#DDDDF0;font-family:Menlo,monospace;font-size:12px}")
        self._place()

    def _place(self):
        x, y, w, h = self.region
        g = QtGui.QGuiApplication.primaryScreen().geometry()
        self.adjustSize()
        cw, ch = 220, 46
        if y + h + 8 + ch <= g.bottom():
            px, py = x, y + h + 8
        elif y - 8 - ch >= g.top():
            px, py = x, y - 8 - ch
        elif x + w + 8 + cw <= g.right():
            px, py = x + w + 8, y
        else:
            px, py = g.left() + 12, g.top() + 12
        self.move(int(px), int(py))

    def toggle(self):
        if not self.recording:
            self.recording = True
            self.btn.setText("■  Dừng")
            self.timer.start()
            self._tick()                      # chụp khung đầu ngay
        else:
            self.stop()

    def _tick(self):
        import numpy as np
        shot = capture.capture_region(*self.region)
        if shot is None or shot.image is None:
            return
        img = shot.image.convert("RGB")
        sig = _sig(img)
        if self.last_sig is not None and self.last_sig.shape == sig.shape:
            if float(np.abs(self.last_sig - sig).mean()) < DUP_EPS:
                return                        # trùng (đứng yên) → bỏ
        self.frames.append(img)
        self.last_sig = sig
        self.lbl.setText("%d khung" % len(self.frames))

    def keyPressEvent(self, e):
        if e.key() in (QtCore.Qt.Key.Key_Escape, QtCore.Qt.Key.Key_Space):
            self.stop()

    def stop(self):
        self.timer.stop()
        self.hide()
        n = len(self.frames)
        print("\n■ Dừng — thu được %d khung." % n)
        if n < 2:
            print("✗ Quá ít khung (cần ≥2). Thử lại, cuộn chậm hơn.")
            QtWidgets.QApplication.quit()
            return
        os.makedirs(OUT_DIR, exist_ok=True)
        for old in os.listdir(OUT_DIR):
            try:
                os.remove(os.path.join(OUT_DIR, old))
            except OSError:
                pass
        for i, f in enumerate(self.frames):
            f.save(os.path.join(OUT_DIR, "frame_%03d.png" % i))
        print("• Khung lưu ở %s" % OUT_DIR)
        try:
            out, report = stitch.stitch_frames(self.frames)
            out.save(STITCH_OUT)
            joined = sum(1 for r in report if r["s"] > 0)
            dup = sum(1 for r in report if r["s"] == 0)
            warn = sum(1 for r in report if "NGỜ" in r["note"] or "nhanh" in r["note"])
            print("• Ghép: %d khung nối, %d bỏ-trùng, %d cảnh-báo" % (joined, dup, warn))
            print("• Kích thước ảnh dài: %d×%d" % (out.width, out.height))
            print("• ẢNH GHÉP: %s" % STITCH_OUT)
            if warn:
                print("  ⚠ Có %d đường ghép độ tin cậy thấp — soi kỹ chỗ đó." % warn)
                for r in report:
                    if "NGỜ" in r["note"] or "nhanh" in r["note"]:
                        print("    khung #%d: s=%d err=%s (%s)"
                              % (r["i"], r["s"], r["err"], r["note"]))
        except Exception as e:
            print("✗ Ghép lỗi: %s" % e)
        QtWidgets.QApplication.quit()


def main():
    app = QtWidgets.QApplication(sys.argv)
    state = {}

    def on_selected(qrect):
        r = (qrect.x(), qrect.y(), qrect.width(), qrect.height())
        if r[2] < 8 or r[3] < 8:
            print("✗ Vùng quá nhỏ."); app.quit(); return
        print("• Vùng chọn: x=%d y=%d w=%d h=%d" % r, flush=True)
        print("  → Bấm [▶ Bắt đầu] rồi CUỘN TAY xuống; xong bấm [■ Dừng] (hoặc Space/Esc).", flush=True)
        rec = Recorder(r)
        state["rec"] = rec
        rec.show()
        rec.raise_()
        rec.activateWindow()

    ov = SelectionOverlay(mode="free", frozen=None)
    ov.selected.connect(on_selected)
    ov.cancelled.connect(app.quit)
    state["ov"] = ov
    ov.start()
    print("• Khoanh VÙNG TIN NHẮN (tránh header/thanh nhập). Esc để huỷ.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
