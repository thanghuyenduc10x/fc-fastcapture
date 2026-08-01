"""
spike_selfscroll.py — SPIKE end-to-end SẠCH, không cần computer-use.

Một cửa sổ Qt luôn-trên-cùng hiển thị nội dung dài (chữ khử-răng-cưa THẬT), tự
CUỘN bằng code từng nấc, và tại mỗi nấc tự CHỤP viewport qua mss (đúng pipeline
capture.capture_region của app) rồi GHÉP bằng stitch.py. Vì cửa sổ nằm trên cùng
nên mss chụp đúng nội dung THẬT của nó (không dính screenshot-filtering).

Đo: chiều cao ảnh ghép so với ground-truth (số nấc × bước + viewport) và có lộ
đường ghép không. Lưu /tmp/spike_selfscroll_stitch.png.
"""
import sys
from PyQt6 import QtWidgets, QtCore, QtGui

import capture
import stitch

W = 820
VH = 820                      # cao viewport
CONTENT_H = 6000
STEP = 220                    # bước cuộn mỗi nấc (px logic)


def make_content():
    pm = QtGui.QPixmap(W - 24, CONTENT_H)
    pm.fill(QtGui.QColor("#f7f7fa"))
    p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)
    f = QtGui.QFont("Helvetica", 15)
    p.setFont(f)
    words = ["quy trình", "hệ thống", "tính năng", "người dùng", "dữ liệu",
             "màn hình", "ảnh chụp dài", "cuộn xuống", "ghép khung",
             "kiểm thử", "riêng tư", "phím tắt", "thư mục", "clipboard"]
    y, i, LH = 20, 1, 27
    while y < CONTENT_H - 30:
        if i % 10 == 0:
            p.fillRect(12, y - 2, W - 48, LH - 4, QtGui.QColor("#e4eeff"))
        p.setPen(QtGui.QColor("#1e1e28"))
        txt = "Dòng %03d — %s." % (i, " ".join(
            words[(i * j) % len(words)] for j in range(1, (i % 6) + 3)))
        p.drawText(22, y + 18, txt)
        y += LH
        i += 1
    p.end()
    return pm


class Demo(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(QtCore.Qt.WindowType.FramelessWindowHint |
                            QtCore.Qt.WindowType.WindowStaysOnTopHint)
        self.setGeometry(360, 90, W, VH)
        self.scroll = QtWidgets.QScrollArea(self)
        self.scroll.setGeometry(0, 0, W, VH)
        self.scroll.setVerticalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lbl = QtWidgets.QLabel()
        lbl.setPixmap(make_content())
        self.scroll.setWidget(lbl)
        self.frames = []
        self.pos = 0
        QtCore.QTimer.singleShot(400, self._loop)

    def _viewport_rect(self):
        vp = self.scroll.viewport()
        g = vp.mapToGlobal(QtCore.QPoint(0, 0))
        return g.x(), g.y(), vp.width(), vp.height()

    def _loop(self):
        # chụp vị trí hiện tại
        shot = capture.capture_region(*self._viewport_rect())
        if shot and shot.image:
            self.frames.append(shot.image.convert("RGB"))
        bar = self.scroll.verticalScrollBar()
        if self.pos >= bar.maximum():
            return self._finish()
        self.pos = min(self.pos + STEP, bar.maximum())
        bar.setValue(self.pos)
        QtCore.QTimer.singleShot(180, self._loop)   # chờ render rồi chụp nấc sau

    def _finish(self):
        n = len(self.frames)
        print("Đã chụp %d khung (bước %dpx)." % (n, STEP), flush=True)
        try:
            out, report = stitch.stitch_frames(self.frames)
            out.save("/tmp/spike_selfscroll_stitch.png")
            joined = sum(1 for r in report if r["s"] > 0)
            warn = [r for r in report if "NGỜ" in r["note"] or "nhanh" in r["note"]]
            # ground-truth chiều cao (theo tỉ lệ retina của khung)
            scale = self.frames[0].height / VH
            gt = int((self.pos + VH) * scale)
            print("Ảnh ghép: %dx%d px" % (out.width, out.height), flush=True)
            print("Ground-truth cao ≈ %d px · lệch = %d px" % (gt, out.height - gt),
                  flush=True)
            print("Khung nối: %d · cảnh báo: %d" % (joined, len(warn)), flush=True)
            print("→ /tmp/spike_selfscroll_stitch.png", flush=True)
        except Exception as e:
            print("Ghép lỗi: %s" % e, flush=True)
        QtWidgets.QApplication.quit()


def main():
    app = QtWidgets.QApplication(sys.argv)
    d = Demo()
    d.show()
    d.raise_()
    d.activateWindow()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
