"""
update_ui.py — Giao diện cập nhật trong app (10X sáng).

- UpdateManager: kiểm tra nền 10 giây sau khi mở app, rồi 6 giờ một lần. Có
  bản mới → hiện thẻ "Có bản mới" ở góc màn hình (thông báo) + dòng trong menu.
- UpdateWindow: thẻ thông báo / hộp cập nhật. Bấm "Cập nhật ngay" → tải (thanh
  tiến độ) → kiểm chữ ký → "Đang khởi động lại…" → app thoát, script cài đè
  rồi mở lại bản mới.

Mạng chạy trong QThread nên app không đơ.
"""
from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt, pyqtSignal

import theme
import updater

_FIRST_CHECK_MS = 10 * 1000
_EVERY_MS = 6 * 60 * 60 * 1000


class _CheckWorker(QtCore.QThread):
    done = pyqtSignal(object, str)      # info|None, error text

    def run(self):
        try:
            self.done.emit(updater.check(), "")
        except updater.UpdateError as e:
            self.done.emit(None, str(e))
        except Exception as e:  # never crash the app over an update check
            self.done.emit(None, "lỗi không rõ (%s)." % e.__class__.__name__)


class _DownloadWorker(QtCore.QThread):
    progress = pyqtSignal(int, int)
    done = pyqtSignal(str, str)         # path, error text

    def __init__(self, info, parent=None):
        super().__init__(parent)
        self.info = info
        self._stop = False

    def cancel(self):
        self._stop = True

    def run(self):
        try:
            path = updater.download(
                self.info, progress=lambda d, t: self.progress.emit(d, t),
                cancelled=lambda: self._stop)
            self.done.emit(path, "")
        except updater.UpdateError as e:
            self.done.emit("", str(e))
        except Exception as e:
            self.done.emit("", "lỗi không rõ (%s)." % e.__class__.__name__)


def _mb(n):
    return ("%.1f" % (n / 1048576.0)).replace(".", ",")


class UpdateWindow(QtWidgets.QWidget):
    """Thẻ cập nhật: báo có bản mới, tải, cài, hoặc báo lỗi kèm Thử lại."""

    quitRequested = pyqtSignal()        # app must quit so the installer runs
    laterClicked = pyqtSignal()

    def __init__(self, info, parent=None):
        super().__init__(parent)
        self.info = info
        self._worker = None
        self.setWindowTitle("Cập nhật FC-FastCapture")
        self.setWindowFlags(Qt.WindowType.Window
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setStyleSheet(theme.app_qss())
        self.setFixedWidth(420)
        self._build()
        self._show_state("available")

    # ── layout ───────────────────────────────────────────────────────────
    def _build(self):
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)

        head = QtWidgets.QHBoxLayout()
        head.setSpacing(14)
        mark = QtWidgets.QLabel()
        try:
            mark.setPixmap(theme.fc_mark(44))
        except Exception:
            pass
        mark.setFixedSize(44, 44)
        head.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        col = QtWidgets.QVBoxLayout()
        col.setSpacing(2)
        self.eyebrow = QtWidgets.QLabel("CẬP NHẬT")
        self.eyebrow.setProperty("role", "eyebrow")
        col.addWidget(self.eyebrow)
        self.title = QtWidgets.QLabel()
        self.title.setWordWrap(True)
        self.title.setStyleSheet(
            "font-family:'%s';font-size:24px;font-weight:400;color:%s;"
            % (theme.family("heading"), theme.TEXT_PRIMARY))
        col.addWidget(self.title)
        head.addLayout(col, 1)
        self.chip = QtWidgets.QLabel()
        head.addWidget(self.chip, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(head)

        self.body = QtWidgets.QLabel()
        self.body.setWordWrap(True)
        self.body.setStyleSheet("color:%s;font-size:14px;" % theme.TEXT_SECONDARY)
        root.addWidget(self.body)

        self.notes = QtWidgets.QLabel()
        self.notes.setWordWrap(True)
        self.notes.setTextFormat(Qt.TextFormat.PlainText)
        self.notes.setStyleSheet(
            "QLabel{background:%s;color:%s;border-radius:%dpx;padding:10px 12px;"
            "font-size:13px;}" % (theme.CONTROL, theme.TEXT_SECONDARY,
                                  theme.RADIUS_PANEL))
        root.addWidget(self.notes)

        self.bar = QtWidgets.QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.bar.setStyleSheet(
            "QProgressBar{background:%s;border:none;border-radius:4px;}"
            "QProgressBar::chunk{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            "stop:0 %s, stop:1 %s);border-radius:4px;}"
            % (theme.CONTROL, theme.ACCENT, theme.ACCENT_FILL))
        root.addWidget(self.bar)
        self.bar_lbl = QtWidgets.QLabel()
        self.bar_lbl.setProperty("role", "muted")
        root.addWidget(self.bar_lbl)

        root.addSpacing(4)
        btns = QtWidgets.QHBoxLayout()
        btns.setSpacing(8)
        btns.addStretch(1)
        self.later_btn = QtWidgets.QPushButton("Để sau")
        self.later_btn.setStyleSheet(theme.qss_secondary_btn())
        self.later_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.later_btn.clicked.connect(self._later)
        btns.addWidget(self.later_btn)
        self.go_btn = QtWidgets.QPushButton("Cập nhật ngay")
        self.go_btn.setStyleSheet(theme.qss_primary_btn())
        self.go_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.go_btn.setMinimumWidth(140)
        self.go_btn.clicked.connect(self._start)
        theme.hover_lift(self.go_btn)
        btns.addWidget(self.go_btn)
        root.addLayout(btns)

    def _chip(self, text, fg, bg):
        self.chip.setText(text)
        self.chip.setStyleSheet(
            "color:%s;background:%s;font-size:12px;font-weight:600;"
            "padding:3px 10px;border-radius:10px;" % (fg, bg))

    def _show_state(self, state, detail=""):
        i = self.info
        self.bar.setVisible(state == "downloading")
        self.bar_lbl.setVisible(state == "downloading")
        self.notes.setVisible(state == "available" and bool(i.get("notes")))
        self.later_btn.setVisible(state != "installing")
        if state == "available":
            self.title.setText("Có bản mới %s" % i["version"])
            self._chip("Bản mới", theme.ACCENT_HOVER, theme.ACCENT_SOFT)
            size = (" · %s MB" % _mb(i["size"])) if i.get("size") else ""
            self.body.setText("Bạn đang dùng bản %s. Cập nhật mất khoảng một "
                              "phút, app sẽ tự mở lại." % i["current"])
            self.notes.setText(i.get("notes", ""))
            self.go_btn.setText("Cập nhật ngay" + size)
            self.go_btn.setEnabled(True)
            self.later_btn.setText("Để sau")
        elif state == "downloading":
            self.title.setText("Đang tải bản %s" % i["version"])
            self._chip("Đang tải", theme.TEXT_SECONDARY, theme.CONTROL)
            self.body.setText("Bạn vẫn dùng app bình thường trong lúc tải.")
            self.bar.setRange(0, 0)
            self.bar_lbl.setText("Đang kết nối…")
            self.go_btn.setText("Đang tải…")
            self.go_btn.setEnabled(False)
            self.later_btn.setText("Huỷ")
        elif state == "installing":
            self.title.setText("Đang cài bản mới")
            self._chip("Đã kiểm chữ ký", theme.SUCCESS, theme.SUCCESS_BG)
            self.body.setText("App tắt trong giây lát rồi tự mở lại bản %s."
                              % i["version"])
            self.go_btn.setText("Đang cài…")
            self.go_btn.setEnabled(False)
        elif state == "error":
            self.title.setText("Chưa cập nhật được")
            self._chip("Lỗi", theme.DANGER, theme.DANGER_BG)
            self.body.setText("Không cập nhật được: " + detail)
            self.go_btn.setText("Thử lại")
            self.go_btn.setEnabled(True)
            self.later_btn.setText("Đóng")
        self.adjustSize()

    # ── actions ──────────────────────────────────────────────────────────
    def _start(self):
        if self._worker is not None:
            return
        if not updater.can_self_install():
            self._show_state("error", "đang chạy từ mã nguồn (bản dev) nên "
                             "không tự cài. Tải bản mới ở trang chủ.")
            return
        self._show_state("downloading")
        w = _DownloadWorker(self.info, self)
        w.progress.connect(self._on_progress)
        w.done.connect(self._on_downloaded)
        self._worker = w
        w.start()

    def _on_progress(self, done, total):
        if total > 0:
            self.bar.setRange(0, 1000)
            self.bar.setValue(int(done * 1000 / total))
            self.bar_lbl.setText("%s / %s MB" % (_mb(done), _mb(total)))
        else:
            self.bar_lbl.setText("%s MB" % _mb(done))

    def _on_downloaded(self, path, err):
        self._worker = None
        if err:
            if "đã huỷ" in err:
                self._show_state("available")
            else:
                self._show_state("error", err)
            return
        try:
            self._show_state("installing")
            updater.install_and_restart(path)
        except updater.UpdateError as e:
            updater.cleanup(path)
            self._show_state("error", str(e))
            return
        # Let the "Đang khởi động lại" state paint, then quit so the installer
        # script (waiting on our PID) can swap the app and relaunch it.
        QtCore.QTimer.singleShot(700, self.quitRequested.emit)

    def _later(self):
        if self._worker is not None:
            self._worker.cancel()
            return
        self.laterClicked.emit()
        theme.fade_out(self, self.hide)

    def closeEvent(self, event):
        if self._worker is not None:
            self._worker.cancel()
        super().closeEvent(event)

    # ── presentation ─────────────────────────────────────────────────────
    def show_corner(self):
        """Show as a notification card in the bottom-right corner."""
        self.adjustSize()
        try:
            screen = QtGui.QGuiApplication.primaryScreen()
            geo = screen.availableGeometry()
            self.move(geo.right() - self.width() - 24,
                      geo.bottom() - self.height() - 24)
        except Exception:
            pass
        self.show()
        self.raise_()
        try:
            import platform_backend
            platform_backend.activate_app()
        except Exception:
            pass
        self.activateWindow()
        theme.pop_in(self, dy=14)


class UpdateManager(QtCore.QObject):
    """Kiểm tra nền + giữ trạng thái 'có bản mới' cho menu và Cài đặt."""

    availabilityChanged = pyqtSignal(object)     # info | None
    checkFinished = pyqtSignal(object, str)      # info | None, error

    def __init__(self, quit_cb, parent=None):
        super().__init__(parent)
        self.pending = None
        self._quit_cb = quit_cb
        self._worker = None
        self._win = None
        self._dismissed = None          # version the user said "Để sau" to
        self._silent = True
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(_EVERY_MS)
        self._timer.timeout.connect(lambda: self.check(silent=True))

    def start(self):
        QtCore.QTimer.singleShot(_FIRST_CHECK_MS, lambda: self.check(silent=True))
        self._timer.start()

    def check(self, silent=False):
        """silent=True: chỉ hiện thông báo khi có bản mới, không báo lỗi."""
        if self._worker is not None:
            return
        self._silent = silent
        w = _CheckWorker(self)
        w.done.connect(self._on_checked)
        self._worker = w
        w.start()

    def _on_checked(self, info, err):
        self._worker = None
        if info is not None or not err:
            self.pending = info
            self.availabilityChanged.emit(info)
        self.checkFinished.emit(info, err)
        if info is None:
            return
        if self._silent and self._dismissed == info["version"]:
            return
        self.open_window()

    def open_window(self):
        if self.pending is None:
            return
        if self._win is not None and self._win.info["version"] == self.pending["version"]:
            if self._win.isVisible():
                self._win.raise_()
                self._win.activateWindow()
                return
        else:
            self._win = UpdateWindow(self.pending)
            self._win.quitRequested.connect(self._quit_cb)
            self._win.laterClicked.connect(self._on_later)
        if self._win._worker is None:
            self._win._show_state("available")
        self._win.show_corner()

    def _on_later(self):
        if self.pending:
            self._dismissed = self.pending["version"]
