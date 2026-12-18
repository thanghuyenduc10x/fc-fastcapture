"""
theme.py — FC-FastCapture brand design system ("10XLifeOS").

SINGLE SOURCE OF TRUTH for every color, font, radius, spacing value and the
global QSS stylesheet. Every other module imports brand values from here so the
design stays perfectly consistent and is trivial to re-tune in one place.

Pure-data constants (colors / radii / strings) import with no Qt dependency.
Anything that touches QFont / QColor / QFontDatabase is wrapped in functions that
must be called AFTER a QApplication exists.

Target: Python 3.9+, PyQt6.
"""
from __future__ import annotations

import os

# ─────────────────────────────────────────────────────────────────────────────
# Identity
# ─────────────────────────────────────────────────────────────────────────────
APP_NAME = "FC-FastCapture"
APP_VERSION = "1.7.0"        # single source of truth — build scripts + About read this
BRAND = "10XLifeOS"
SIGNATURE = "Dev by Thắng Huyền Đức · 10X-LifeOS.Com"

# ─────────────────────────────────────────────────────────────────────────────
# Colors (the 10XLifeOS palette — exact brand values)
# ─────────────────────────────────────────────────────────────────────────────
# 10X BizOS Design System (light only). Values copied from its tokens.json:
# cream page, white cards with a hairline border, ONE terracotta accent.
# accent-fill (#c96028) is for small marks only, never for text.
BG = "#faf8f4"               # bg: page / window background (cream)
PANEL = "#ffffff"            # card: panels, bars, popups
CONTROL = "#f4f2ee"          # inset: secondary-button fill, wells, hover
CONTROL_BORDER = "#868c98"   # control: input / checkbox borders (3.4:1)
PANEL_BORDER = "#e0e3e8"     # line: card border, dividers
SECONDARY_BORDER = "#d5d9e0" # border: secondary buttons, chips

ACCENT = "#a84f20"           # accent: primary button, link, selected
ACCENT_HOVER = "#8f421a"     # accent-hover: hover / pressed
ACCENT_PRESSED = "#8f421a"
ACCENT_FILL = "#c96028"      # accent-fill: dots, icon details only
ACCENT_SOFT = "#f6e6da"      # accent-soft: "do now" fill, open chip
ACCENT_TINT = "#fbefe8"      # accent-tint: selected nav / tool background
ON_ACCENT = "#ffffff"        # text & icons on accent
# Primary-button sheen: a quiet top-to-bottom shift around accent, with a
# lighter top edge. White text stays >= 4.99:1 on the lightest stop.
GLOSS_TOP = "#b05628"
GLOSS_BOTTOM = "#a24b1e"
GLOSS_EDGE = "#c4703f"
GLOSS = ("qlineargradient(x1:0,y1:0,x2:0,y2:1,"
         f"stop:0 {GLOSS_TOP}, stop:1 {GLOSS_BOTTOM})")
GLOSS_HOVER = ("qlineargradient(x1:0,y1:0,x2:0,y2:1,"
               f"stop:0 #9a4a20, stop:1 {ACCENT_HOVER})")

TEXT_PRIMARY = "#0f1729"      # ink
TEXT_SECONDARY = "#1e2a44"    # ink-2: icons, nav items, descriptions
TEXT_MUTED = "#5d6370"        # muted: hints, times, captions (6.0:1 on card)

NAVY = "#0f1729"             # max ONE navy surface per screen
ON_NAVY = "#eef1f6"
ON_NAVY_MUTED = "#a9b2c3"
ACCENT_ON_NAVY = "#e89060"

ANNOTATION = "#C96028"       # arrows / text / rect default (drawn ON images)
SUCCESS = "#2c7349"          # ok
SUCCESS_BG = "#e2f0e6"       # ok-bg
WARN = "#7a5000"
WARN_BG = "#fbefd5"
DANGER = "#b3261e"
DANGER_BG = "#fdecea"

ACCENT_LIGHT = ACCENT_FILL
ACCENT_GLOW = "#0f1729"      # neutral ink-tinted drop-shadow color

# Annotation color swatches the editor offers (first = brand accent default).
SWATCHES = ["#C96028", "#EF4444", "#FACC15", "#4ADE80",
            "#3B82F6", "#A855F7", "#FFFFFF", "#111111"]
# Highlighter colors (semi-transparent feel) keyed off swatches.
HIGHLIGHT = "#FACC15"
# Pen thickness presets: (label, px).
THICKNESSES = [("Mảnh", 2), ("Vừa", 4), ("Đậm", 7)]

# Capture overlay dimming (neutral dark veil over the screen)
OVERLAY_DIM = "rgba(0, 0, 0, 0.50)"
# Brighter tint of the live selection rectangle border
SELECTION_BORDER = ACCENT

# ─────────────────────────────────────────────────────────────────────────────
# Geometry / spacing
# ─────────────────────────────────────────────────────────────────────────────
RADIUS_BUTTON = 6            # radius-btn
RADIUS_PANEL = 8             # radius-card
RADIUS_DIALOG = 12           # radius-dialog
TARGET_MIN = 44              # target-min (minimum hit area)
PAD = 14                      # generous padding 12–16px
PAD_SM = 10
GAP = 10

TRANSITION = "0.2s"          # documented; Qt has no CSS transition but we keep
                             # the value here as the single source of truth.

# ─────────────────────────────────────────────────────────────────────────────
# Font family preference stacks (first available wins, else Qt default)
# ─────────────────────────────────────────────────────────────────────────────
# 10X fonts, both with full Vietnamese diacritics. Bundled in assets/fonts so
# every machine renders the same: Fraunces (weight 400 only) for page titles
# and big numbers, Be Vietnam Pro for everything else (400 text, 500 nav,
# 600 titles & buttons, 800 only for the brand word).
HEADING_STACK = ["Fraunces", "Georgia", "Times New Roman"]
BODY_STACK = ["Be Vietnam Pro", ".AppleSystemUIFont", "Segoe UI", "Arial"]
NUMBER_STACK = BODY_STACK   # numbers use Be Vietnam Pro (tabular in QSS)

# Bundled fonts directory (assets/fonts/*.ttf), registered by load_fonts().
_FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "assets", "fonts")

_FONTS_LOADED = False
_RESOLVED = {}  # role -> resolved family string (cached after QApplication)


# ─────────────────────────────────────────────────────────────────────────────
# Color helpers  (require QtGui — call after QApplication or at least import-safe)
# ─────────────────────────────────────────────────────────────────────────────
def qcolor(value):
    """Convert a brand color string ('#RRGGBB' or 'rgba(r,g,b,a)') to QColor."""
    from PyQt6.QtGui import QColor
    if value is None:
        return QColor(0, 0, 0, 0)
    v = value.strip()
    if v.startswith("rgba") or v.startswith("rgb"):
        inside = v[v.index("(") + 1:v.index(")")]
        parts = [p.strip() for p in inside.split(",")]
        r, g, b = int(float(parts[0])), int(float(parts[1])), int(float(parts[2]))
        a = int(float(parts[3]) * 255) if len(parts) > 3 else 255
        return QColor(r, g, b, a)
    c = QColor(v)
    if not c.isValid():
        c = QColor("#000000")
    return c


# ─────────────────────────────────────────────────────────────────────────────
# Font loading / resolution  (call load_fonts() once after QApplication())
# ─────────────────────────────────────────────────────────────────────────────
def load_fonts():
    """Register any bundled .ttf fonts. Safe to call once after QApplication."""
    global _FONTS_LOADED
    if _FONTS_LOADED:
        return
    try:
        from PyQt6.QtGui import QFontDatabase, QGuiApplication
        # QFontDatabase access before a QGuiApplication is a non-catchable
        # qFatal (SIGABRT). Never touch it until the app exists.
        if QGuiApplication.instance() is None:
            return
        loaded = 0
        if os.path.isdir(_FONTS_DIR):
            for fn in sorted(os.listdir(_FONTS_DIR)):
                if fn.lower().endswith((".ttf", ".otf")):
                    if QFontDatabase.addApplicationFont(
                            os.path.join(_FONTS_DIR, fn)) >= 0:
                        loaded += 1
        if loaded == 0:
            # Build without assets/fonts (Windows CI): use the embedded copy.
            try:
                import base64
                from PyQt6.QtCore import QByteArray
                import fonts_embed
                for _name, chunks in fonts_embed.FONTS.items():
                    data = base64.b64decode("".join(chunks))
                    QFontDatabase.addApplicationFontFromData(QByteArray(data))
            except Exception:
                pass
    except Exception:
        return
    _FONTS_LOADED = True


def _available_families():
    # IMPORTANT: QFontDatabase.families() before a QGuiApplication exists raises
    # an uncatchable Qt qFatal → SIGABRT. Guard on the app instance so app_qss()
    # / family() are always safe to call (they just fall back to system fonts).
    try:
        from PyQt6.QtGui import QFontDatabase, QGuiApplication
        if QGuiApplication.instance() is None:
            return set()
        return set(QFontDatabase.families())
    except Exception:
        return set()


def family(role):
    """Return the best available family for 'heading' | 'body' | 'number'."""
    if role in _RESOLVED:
        return _RESOLVED[role]
    stacks = {"heading": HEADING_STACK, "body": BODY_STACK, "number": NUMBER_STACK}
    stack = stacks.get(role, BODY_STACK)
    avail = _available_families()
    chosen = stack[-1]
    for fam in stack:
        if fam in avail:
            chosen = fam
            break
    _RESOLVED[role] = chosen
    return chosen


def _qweight(weight):
    from PyQt6.QtGui import QFont
    table = [
        (100, QFont.Weight.Thin), (200, QFont.Weight.ExtraLight),
        (300, QFont.Weight.Light), (400, QFont.Weight.Normal),
        (500, QFont.Weight.Medium), (600, QFont.Weight.DemiBold),
        (700, QFont.Weight.Bold), (800, QFont.Weight.ExtraBold),
        (900, QFont.Weight.Black),
    ]
    best = QFont.Weight.Normal
    bestd = 1e9
    for val, enum in table:
        d = abs(val - weight)
        if d < bestd:
            bestd, best = d, enum
    return best


def font(role, size, weight=400, italic=False):
    """Build a QFont for a brand role.

    role: 'heading' | 'body' | 'number'
    size: point size (int)
    weight: 100..900 CSS-style
    """
    from PyQt6.QtGui import QFont
    if role == "heading":
        weight = 400            # Fraunces is used at 400 only (10X rule)
    f = QFont(family(role), size)
    try:
        f.setWeight(_qweight(weight))
    except Exception:
        f.setBold(weight >= 600)
    f.setItalic(italic)
    if role == "heading":
        f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100.0)
    return f


# Convenience builders ----------------------------------------------------------
def heading_font(size=18, weight=400):
    return font("heading", size, weight)


def brand_font(size=14):
    """Be Vietnam Pro 800: only for the brand word / FC monogram."""
    return font("body", size, 800)


def body_font(size=13, weight=400):
    return font("body", size, weight)


def number_font(size=13, weight=500):
    return font("number", size, weight)


# ─────────────────────────────────────────────────────────────────────────────
# QSS — global application stylesheet + reusable component snippets
# ─────────────────────────────────────────────────────────────────────────────
def app_qss():
    """Global stylesheet applied to the whole QApplication (10X light).

    Styles base widgets, primary/secondary/ghost buttons (selected via the
    'variant' dynamic property), inputs, checkboxes, labels (via the 'role'
    dynamic property), scrollbars and tooltips, all from brand constants.
    """
    return f"""
    * {{
        font-family: "{family('body')}";
        color: {TEXT_PRIMARY};
        outline: none;
    }}
    QWidget {{
        background-color: {BG};
        color: {TEXT_PRIMARY};
    }}
    QWidget#panel, QFrame#panel {{
        background-color: {PANEL};
        border: 1px solid {PANEL_BORDER};
        border-radius: {RADIUS_PANEL}px;
    }}
    QLabel {{ background: transparent; }}

    /* Primary button (accent) */
    QPushButton {{
        background: {GLOSS};
        color: {ON_ACCENT};
        border: 1px solid {ACCENT_HOVER};
        border-top-color: {GLOSS_EDGE};
        border-radius: {RADIUS_BUTTON}px;
        padding: 9px 18px;
        min-height: 24px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background: {GLOSS_HOVER}; border-color: {ACCENT_HOVER};
    }}
    QPushButton:pressed {{
        background: {ACCENT_HOVER}; border-color: {ACCENT_HOVER};
        padding-top: 10px; padding-bottom: 8px;
    }}
    QPushButton:focus {{ border: 2px solid {ACCENT_HOVER}; }}
    QPushButton:disabled {{
        background-color: {CONTROL}; border-color: {PANEL_BORDER};
        color: {TEXT_MUTED};
    }}

    /* Secondary button (white with border) */
    QPushButton[variant="secondary"] {{
        background-color: {PANEL};
        border: 1px solid {SECONDARY_BORDER};
        color: {TEXT_PRIMARY};
    }}
    QPushButton[variant="secondary"]:hover,
    QPushButton[variant="secondary"]:pressed {{
        background-color: {CONTROL}; border-color: {CONTROL_BORDER};
    }}
    QPushButton[variant="secondary"]:focus {{ border: 2px solid {ACCENT}; }}

    /* Ghost / icon tool button (toolbars & floating bar) */
    QPushButton[variant="ghost"] {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: {RADIUS_BUTTON}px;
        padding: 6px 8px;
        color: {TEXT_SECONDARY};
        font-weight: 500;
    }}
    QPushButton[variant="ghost"]:hover {{
        background-color: {CONTROL};
        color: {TEXT_PRIMARY};
    }}
    QPushButton[variant="ghost"]:checked {{
        background-color: {ACCENT_TINT};
        color: {TEXT_PRIMARY};
        border: 1px solid {ACCENT};
        font-weight: 600;
    }}

    /* Inputs */
    QLineEdit, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QTextEdit, QComboBox {{
        background-color: {PANEL};
        border: 1px solid {CONTROL_BORDER};
        border-radius: {RADIUS_BUTTON}px;
        padding: 8px 12px;
        color: {TEXT_PRIMARY};
        selection-background-color: {ACCENT_SOFT};
        selection-color: {TEXT_PRIMARY};
    }}
    QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
    QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{
        border: 2px solid {ACCENT};
        padding: 7px 11px;
    }}
    QSpinBox::up-button, QSpinBox::down-button {{ width: 0px; border: none; }}

    /* Checkbox */
    QCheckBox {{ spacing: 10px; color: {TEXT_PRIMARY}; background: transparent; }}
    QCheckBox::indicator {{
        width: 18px; height: 18px;
        border-radius: 4px;
        border: 1px solid {CONTROL_BORDER};
        background-color: {PANEL};
    }}
    QCheckBox::indicator:hover {{ border: 1px solid {ACCENT}; }}
    QCheckBox::indicator:checked {{
        background-color: {ACCENT};
        border: 1px solid {ACCENT};
        image: none;
    }}

    /* Labels via role property */
    QLabel[role="title"] {{
        font-family: "{family('heading')}";
        font-weight: 400;
        font-size: 28px;
        color: {TEXT_PRIMARY};
    }}
    QLabel[role="subtitle"] {{
        font-weight: 600;
        font-size: 15px;
        color: {TEXT_PRIMARY};
    }}
    QLabel[role="eyebrow"] {{
        font-weight: 600;
        font-size: 11px;
        letter-spacing: 1px;
        color: {TEXT_MUTED};
    }}
    QLabel[role="signature"] {{
        color: {TEXT_MUTED};
        font-size: 12px;
    }}
    QLabel[role="muted"] {{ color: {TEXT_MUTED}; font-size: 13px; }}
    QLabel[role="secondary"] {{ color: {TEXT_SECONDARY}; }}
    QLabel[role="size"] {{
        color: {ACCENT};
        font-weight: 600;
        font-size: 13px;
    }}

    QToolTip {{
        background-color: {NAVY};
        color: {ON_NAVY};
        border: none;
        border-radius: {RADIUS_BUTTON}px;
        padding: 6px 8px;
    }}

    QMenu {{
        background-color: {PANEL};
        border: 1px solid {PANEL_BORDER};
        border-radius: {RADIUS_PANEL}px;
        padding: 4px;
    }}
    QMenu::item {{ padding: 7px 14px; border-radius: 4px; color: {TEXT_PRIMARY}; }}
    QMenu::item:selected {{ background-color: {ACCENT_TINT}; }}
    QMenu::separator {{ height: 1px; background: {PANEL_BORDER}; margin: 4px 8px; }}

    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{
        background: {SECONDARY_BORDER}; border-radius: 5px; min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {CONTROL_BORDER}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    """


# Reusable QSS snippets for frameless / translucent windows that style their own
# root container (floating bar, toast, editor toolbar).
def qss_panel():
    return (f"background-color:{PANEL};"
            f"border:1px solid {PANEL_BORDER};"
            f"border-radius:{RADIUS_PANEL}px;")


def qss_primary_btn():
    return (f"QPushButton{{background:{GLOSS};color:{ON_ACCENT};"
            f"border:1px solid {ACCENT_HOVER};border-top-color:{GLOSS_EDGE};"
            f"border-radius:{RADIUS_BUTTON}px;padding:8px 18px;font-weight:600;}}"
            f"QPushButton:hover{{background:{GLOSS_HOVER};"
            f"border-color:{ACCENT_HOVER};}}"
            f"QPushButton:pressed{{background:{ACCENT_HOVER};"
            f"border-color:{ACCENT_HOVER};padding-top:9px;padding-bottom:7px;}}")


def qss_secondary_btn():
    return (f"QPushButton{{background:{PANEL};color:{TEXT_PRIMARY};"
            f"border:1px solid {SECONDARY_BORDER};"
            f"border-radius:{RADIUS_BUTTON}px;padding:8px 18px;font-weight:600;}}"
            f"QPushButton:hover,QPushButton:pressed{{background:{CONTROL};"
            f"border-color:{CONTROL_BORDER};}}")


def qss_tool_btn():
    return (f"QPushButton{{background:transparent;color:{TEXT_SECONDARY};"
            f"border:1px solid transparent;border-radius:{RADIUS_BUTTON}px;"
            f"padding:6px 9px;font-weight:500;}}"
            f"QPushButton:hover{{background:{CONTROL};color:{TEXT_PRIMARY};}}"
            f"QPushButton:checked{{background:{ACCENT_TINT};color:{TEXT_PRIMARY};"
            f"border:1px solid {ACCENT};font-weight:600;}}")


# ─────────────────────────────────────────────────────────────────────────────
# Premium effects + vector icon system (call after a QApplication exists)
# ─────────────────────────────────────────────────────────────────────────────
def apply_glow(widget, color=None, blur=18, dy=6, alpha=36):
    """Attach a soft, subtle NEUTRAL drop shadow (Apple-style) to a widget.
    Defaults are intentionally restrained — no flashy glow. Best-effort."""
    try:
        from PyQt6.QtWidgets import QGraphicsDropShadowEffect
        eff = QGraphicsDropShadowEffect(widget)
        eff.setBlurRadius(blur)
        c = qcolor(color or ACCENT_GLOW)
        c.setAlpha(alpha)
        eff.setColor(c)
        eff.setOffset(0, dy)
        widget.setGraphicsEffect(eff)
        return eff
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Motion: short, calm transitions (150–240 ms, ease-out). Every helper checks
# the OS "Reduce motion" setting first and then just shows the end state.
# ─────────────────────────────────────────────────────────────────────────────
MOTION_FAST = 150
MOTION_BASE = 220
_REDUCE_MOTION = None


def reduce_motion():
    """True when the OS asks for less motion (macOS Reduce Motion, Windows
    'Show animations' off). Cached; any failure means 'motion allowed'."""
    global _REDUCE_MOTION
    if _REDUCE_MOTION is not None:
        return _REDUCE_MOTION
    val = False
    try:
        import sys as _sys
        if _sys.platform == "darwin":
            from AppKit import NSWorkspace
            val = bool(NSWorkspace.sharedWorkspace()
                       .accessibilityDisplayShouldReduceMotion())
        elif _sys.platform.startswith("win"):
            import ctypes
            on = ctypes.c_int(1)
            # SPI_GETCLIENTAREAANIMATION = 0x1042
            if ctypes.windll.user32.SystemParametersInfoW(
                    0x1042, 0, ctypes.byref(on), 0):
                val = not bool(on.value)
    except Exception:
        val = False
    _REDUCE_MOTION = val
    return val


def _keep(widget, anim):
    """Hold a strong ref to a running animation, dropped when it finishes."""
    lst = getattr(widget, "_fc_anims", None)
    if lst is None:
        lst = []
        try:
            widget._fc_anims = lst
        except Exception:
            return
    lst.append(anim)

    def _drop():
        try:
            lst.remove(anim)
        except ValueError:
            pass
    anim.finished.connect(_drop)


def pop_in(window, dy=10, ms=MOTION_BASE):
    """Top-level window entrance: fade 0→1 and rise `dy` px into place.
    Call right AFTER show() once the window sits at its final position."""
    try:
        from PyQt6 import QtCore
        if reduce_motion():
            window.setWindowOpacity(1.0)
            return
        end = window.pos()
        group = QtCore.QParallelAnimationGroup(window)
        fade = QtCore.QPropertyAnimation(window, b"windowOpacity", group)
        fade.setDuration(ms)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic)
        group.addAnimation(fade)
        if dy:
            rise = QtCore.QPropertyAnimation(window, b"pos", group)
            rise.setDuration(ms)
            rise.setStartValue(end + QtCore.QPoint(0, dy))
            rise.setEndValue(end)
            rise.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic)
            group.addAnimation(rise)
        window.setWindowOpacity(0.0)
        _keep(window, group)
        group.start()
    except Exception:
        try:
            window.setWindowOpacity(1.0)
        except Exception:
            pass


def fade_out(window, then=None, ms=MOTION_FAST):
    """Fade a top-level window to 0, then call `then` (e.g. window.close)."""
    try:
        from PyQt6 import QtCore
        if reduce_motion():
            if then:
                then()
            return
        anim = QtCore.QPropertyAnimation(window, b"windowOpacity", window)
        anim.setDuration(ms)
        anim.setStartValue(window.windowOpacity())
        anim.setEndValue(0.0)
        anim.setEasingCurve(QtCore.QEasingCurve.Type.InCubic)
        if then:
            anim.finished.connect(then)
        _keep(window, anim)
        anim.start()
    except Exception:
        if then:
            then()


class _HoverShadow:
    """Event filter: a button's soft shadow deepens on hover and settles back
    (the 'lift' feel of a raised control). Uses one shadow effect per button."""

    def __init__(self, button, rest=(6, 2, 22), hover=(16, 5, 46)):
        from PyQt6 import QtCore, QtWidgets
        self.rest, self.hover = rest, hover
        eff = QtWidgets.QGraphicsDropShadowEffect(button)
        eff.setColor(qcolor("rgba(15,23,41,1)"))
        self._apply(eff, rest)
        button.setGraphicsEffect(eff)
        self.eff = eff
        self.anim = QtCore.QVariantAnimation(button)
        self.anim.setDuration(MOTION_FAST)
        self.anim.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._tick)
        self._from, self._to = rest, rest

        class _F(QtCore.QObject):
            def eventFilter(f, obj, ev):
                t = ev.type()
                if t == QtCore.QEvent.Type.Enter:
                    self._go(self.hover)
                elif t == QtCore.QEvent.Type.Leave:
                    self._go(self.rest)
                return False
        self._filter = _F(button)
        button.installEventFilter(self._filter)

    @staticmethod
    def _apply(eff, v):
        blur, dy, alpha = v
        eff.setBlurRadius(blur)
        eff.setOffset(0, dy)
        c = eff.color()
        c.setAlpha(int(alpha))
        eff.setColor(c)

    def _tick(self, t):
        a, b = self._from, self._to
        self._apply(self.eff, tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))

    def _go(self, target):
        if reduce_motion():
            self._apply(self.eff, target)
            return
        cur = (self.eff.blurRadius(), self.eff.offset().y(),
               self.eff.color().alpha())
        self._from, self._to = cur, target
        self.anim.stop()
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.start()


def hover_lift(button):
    """Give a primary button a soft shadow that rises on hover. Best-effort."""
    try:
        button._fc_lift = _HoverShadow(button)
    except Exception:
        pass
    return button


def icon_hover(button, rest_pm, hover_pm):
    """Swap a tool button's icon to its accent version while hovered."""
    try:
        from PyQt6 import QtCore, QtGui
        rest_i, hover_i = QtGui.QIcon(rest_pm), QtGui.QIcon(hover_pm)
        button.setIcon(rest_i)

        class _F(QtCore.QObject):
            def eventFilter(f, obj, ev):
                t = ev.type()
                if t == QtCore.QEvent.Type.Enter:
                    obj.setIcon(hover_i)
                elif t == QtCore.QEvent.Type.Leave:
                    obj.setIcon(rest_i)
                return False
        button._fc_icon_filter = _F(button)
        button.installEventFilter(button._fc_icon_filter)
    except Exception:
        pass


def qss_bar():
    """Clean flat panel for floating bars / toast (Apple-style, no gradient)."""
    return (f"background:{PANEL};"
            f"border:1px solid {PANEL_BORDER};"
            f"border-radius:{RADIUS_PANEL}px;")


def _icon_canvas(size):
    """Return (QPixmap, QPainter) at 2x dpr with antialiasing for a crisp icon."""
    from PyQt6.QtGui import QPixmap, QPainter
    pm = QPixmap(int(size * 2), int(size * 2))
    pm.setDevicePixelRatio(2.0)
    pm.fill(qcolor("rgba(0,0,0,0)"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    return pm, p


def _stroke(p, color, w):
    from PyQt6.QtGui import QPen
    from PyQt6.QtCore import Qt as _Qt
    pen = QPen(qcolor(color))
    pen.setWidthF(w)
    pen.setCapStyle(_Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(_Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    from PyQt6.QtGui import QBrush
    p.setBrush(_Qt.BrushStyle.NoBrush)


class _Pen:
    """Draw on a 24-unit grid: 1.6 stroke, round caps, one accent detail.
    Mirrors the 10X icon rule (frame 24, stroke 1.6, one accent-fill mark)."""

    def __init__(self, p, size, color, accent):
        self.p, self.u = p, float(size) / 24.0
        self.col, self.acc = color, accent
        self.ink()

    def _pt(self, x, y):
        from PyQt6.QtCore import QPointF
        return QPointF(x * self.u, y * self.u)

    def ink(self, width=1.6):
        _stroke(self.p, self.col, width * self.u)

    def mark(self, width=1.6):
        _stroke(self.p, self.acc, width * self.u)

    def line(self, *xy):
        for i in range(0, len(xy) - 2, 2):
            self.p.drawLine(self._pt(xy[i], xy[i + 1]),
                            self._pt(xy[i + 2], xy[i + 3]))

    def path(self, pts, close=False, fill=None):
        from PyQt6 import QtGui
        from PyQt6.QtCore import Qt as _Qt
        pp = QtGui.QPainterPath()
        pp.moveTo(self._pt(*pts[0]))
        for x, y in pts[1:]:
            pp.lineTo(self._pt(x, y))
        if close:
            pp.closeSubpath()
        if fill is not None:
            self.p.save()
            self.p.setPen(_Qt.PenStyle.NoPen)
            self.p.setBrush(qcolor(fill))
            self.p.drawPath(pp)
            self.p.restore()
        else:
            self.p.drawPath(pp)

    def rect(self, x, y, w, h, r=2.0):
        from PyQt6.QtCore import QRectF
        self.p.drawRoundedRect(QRectF(x * self.u, y * self.u, w * self.u,
                                      h * self.u), r * self.u, r * self.u)

    def circle(self, cx, cy, r, fill=None):
        from PyQt6.QtCore import Qt as _Qt
        if fill is not None:
            self.p.save()
            self.p.setPen(_Qt.PenStyle.NoPen)
            self.p.setBrush(qcolor(fill))
            self.p.drawEllipse(self._pt(cx, cy), r * self.u, r * self.u)
            self.p.restore()
        else:
            self.p.drawEllipse(self._pt(cx, cy), r * self.u, r * self.u)

    def arc(self, x, y, w, h, start, span):
        from PyQt6.QtCore import QRectF
        self.p.drawArc(QRectF(x * self.u, y * self.u, w * self.u, h * self.u),
                       int(start * 16), int(span * 16))


def mode_icon(n, size=22, color=None, accent=None):
    """Capture-mode icon 1..8 (QPixmap): ink strokes + one accent detail."""
    col = color or TEXT_SECONDARY
    acc = accent or ACCENT_FILL
    pm, p = _icon_canvas(size)
    d = _Pen(p, size, col, acc)
    if n == 1:      # Quick: lightning bolt, accent spark
        d.path([(13, 2.5), (5.5, 13.5), (11.5, 13.5), (10.5, 21.5),
                (18.5, 10.5), (12.5, 10.5)], close=True)
        d.circle(19.5, 4.5, 1.4, fill=acc)
    elif n == 2:    # Edit: pencil, accent tip
        d.path([(16, 4), (20, 8), (9, 19), (5, 19), (5, 15)], close=True)
        d.line(14, 6, 18, 10)
        d.path([(5, 15), (9, 19), (5, 19)], close=True, fill=acc)
    elif n == 3:    # Locked size: padlock, accent keyhole
        d.rect(5, 10.5, 14, 10, 2.2)
        d.path([(8, 10.5), (8, 7.5)])
        d.arc(8, 3.5, 8, 8, 180, -180)
        d.path([(16, 7.5), (16, 10.5)])
        d.circle(12, 15.5, 1.6, fill=acc)
    elif n == 4:    # Window: frame, accent title dot
        d.rect(3, 5, 18, 14, 2.2)
        d.line(3, 9.5, 21, 9.5)
        d.circle(6, 7.25, 0.9, fill=acc)
        d.circle(8.8, 7.25, 0.9, fill=col)
    elif n == 5:    # Record GIF: ring, accent core
        d.circle(12, 12, 8.5)
        d.circle(12, 12, 3.6, fill=acc)
    elif n == 6:    # Auto-save: folder, accent arrow
        d.path([(3, 8), (3, 6), (9, 6), (11, 8), (21, 8), (21, 19), (3, 19)],
               close=True)
        d.mark()
        d.line(12, 2.5, 12, 14)
        d.line(8.5, 10.5, 12, 14, 15.5, 10.5)
    elif n == 7:    # OCR: viewfinder, accent first text line
        for x, y, dx, dy in ((3, 3, 1, 1), (21, 3, -1, 1),
                             (3, 21, 1, -1), (21, 21, -1, -1)):
            d.line(x + dx * 4.5, y, x, y, x, y + dy * 4.5)
        d.line(8, 14.5, 14, 14.5)
        d.mark()
        d.line(8, 10, 16, 10)
    elif n == 8:    # Scroll capture: frame, accent down arrow
        d.rect(5, 3, 14, 9, 2)
        d.line(8, 6.5, 16, 6.5)
        d.line(8, 9, 13, 9)
        d.mark()
        d.line(12, 14, 12, 21.5)
        d.line(8.5, 18, 12, 21.5, 15.5, 18)
    p.end()
    return pm


def tool_icon(name, size=20, color=None, accent=None):
    """Editor tool icon (QPixmap): ink strokes + one accent detail."""
    from PyQt6.QtCore import Qt as _Qt, QRectF
    col = color or TEXT_SECONDARY
    acc = accent or ACCENT_FILL
    pm, p = _icon_canvas(size)
    d = _Pen(p, size, col, acc)
    if name == "select":
        d.path([(6, 3.5), (6, 19), (10, 15), (13, 21), (15.5, 20), (12.5, 14),
                (18, 14)], close=True)
        d.circle(18.5, 4.5, 1.4, fill=acc)
    elif name == "text":
        d.line(5, 5, 19, 5)
        d.line(12, 5, 12, 18)
        d.mark(2.0)
        d.line(8, 21, 16, 21)
    elif name == "arrow":
        d.line(5, 19, 18, 6)
        d.mark()
        d.line(10, 5.5, 18.5, 5.5, 18.5, 14)
    elif name == "rect":
        d.rect(3.5, 6, 17, 12, 2)
        d.circle(3.5, 6, 1.6, fill=acc)
    elif name == "highlight":
        d.path([(9, 3), (15, 3), (17, 13), (7, 13)], close=True)
        d.line(10, 13, 10, 16, 14, 16, 14, 13)
        hl = qcolor(acc)
        hl.setAlpha(170)
        p.setPen(_Qt.PenStyle.NoPen)
        p.setBrush(hl)
        u = float(size) / 24.0
        p.drawRoundedRect(QRectF(4 * u, 18.5 * u, 16 * u, 3 * u), u, u)
    elif name == "pen":
        d.path([(15.5, 3.5), (19.5, 7.5), (9, 18), (5, 18), (5, 14)],
               close=True)
        d.mark()
        from PyQt6 import QtGui
        pp = QtGui.QPainterPath()
        u = float(size) / 24.0
        pp.moveTo(3 * u, 21.5 * u)
        pp.cubicTo(8 * u, 18.5 * u, 12 * u, 23.5 * u, 21 * u, 20 * u)
        p.drawPath(pp)
    elif name == "blur":
        for r in range(3):
            for c in range(3):
                x, y = 4 + c * 5.5, 4 + r * 5.5
                if (r, c) == (1, 1):
                    d.p.save()
                    d.p.setPen(_Qt.PenStyle.NoPen)
                    d.p.setBrush(qcolor(acc))
                    d.rect(x, y, 4.5, 4.5, 1)
                    d.p.restore()
                elif (r + c) % 2 == 0:
                    d.rect(x, y, 4.5, 4.5, 1)
    elif name == "step":
        d.circle(12, 12, 8.5)
        f = number_font(max(6, int(size * 0.42)), 600)
        p.setFont(f)
        p.setPen(qcolor(col))
        u = float(size) / 24.0
        p.drawText(QRectF(3.5 * u, 3.5 * u, 17 * u, 17 * u),
                   int(_Qt.AlignmentFlag.AlignCenter), "1")
        d.circle(18.5, 5.5, 1.8, fill=acc)
    elif name in ("undo", "redo"):
        if name == "undo":
            d.path([(5, 9), (15, 9)])
            d.arc(9, 9, 11, 10, 90, -180)
            d.line(15, 19, 9, 19)
            d.mark()
            d.line(8.5, 5, 4.5, 9, 8.5, 13)
        else:
            d.path([(19, 9), (9, 9)])
            d.arc(4, 9, 11, 10, 90, 180)
            d.line(9, 19, 15, 19)
            d.mark()
            d.line(15.5, 5, 19.5, 9, 15.5, 13)
    p.end()
    return pm


# ─────────────────────────────────────────────────────────────────────────────
# FC brand mark — ONE consistent symbol shared by the app icon (.icns), the
# menu-bar tray icon and the floating bar, so all three match.
# ─────────────────────────────────────────────────────────────────────────────
def fc_mark(size, margin_ratio=0.0, radius_ratio=0.24, bg=None, fg="#FFFFFF"):
    """An accent squircle with a white 'FC' monogram (full-bleed by default).

    margin_ratio: transparent margin around the squircle (use ~0.10 for an
                  .icns where macOS expects padding; 0 for tray/bar).
    """
    from PyQt6 import QtGui
    from PyQt6.QtCore import Qt as _Qt, QRectF
    pm, p = _icon_canvas(size)
    S = float(size)
    m = S * margin_ratio
    side = S - 2 * m
    r = side * radius_ratio
    p.setPen(_Qt.PenStyle.NoPen)
    p.setBrush(qcolor(bg or ACCENT))
    p.drawRoundedRect(QRectF(m, m, side, side), r, r)
    # 'FC' monogram, centered, optically nudged.
    f = brand_font(int(side * 0.40))
    p.setFont(f)
    p.setPen(qcolor(fg))
    p.drawText(QRectF(m, m, side, side),
               int(_Qt.AlignmentFlag.AlignCenter), "FC")
    p.end()
    return pm


def app_icon_pixmap(size=1024):
    """The macOS app icon: a rounded accent square with white 'FC', with the
    ~10% transparent margin macOS app icons use."""
    return fc_mark(size, margin_ratio=0.10, radius_ratio=0.235)
