"""A small, calm launcher window: name your hamster once, then start it."""
import math
import random

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QPainter
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)

from . import fonts
from .renderer import HamsterRenderer, Pose

BG = "#faf6f1"
CARD = "#ffffff"
INK = "#3a2c33"
MUTED = "#9a8c92"
LINE = "#ece4dc"
ACCENT = "#d9447f"
ACCENT_DARK = "#c23a73"

STYLE = f"""
QWidget#launcher {{ background: {BG}; }}
QWidget#launcher, QLabel, QLineEdit, QPushButton {{ font-family: {fonts.css(fonts.BODY)}; }}
QLabel {{ color: {INK}; }}
QLabel#title {{ font-family: {fonts.css(fonts.TITLE)}; font-size: 23px; font-weight: normal; }}
QLabel#subtitle {{ color: {MUTED}; font-size: 13px; }}
QLabel#switchLabel {{ font-size: 13px; }}
QWidget#divider {{ background: {LINE}; }}
QLineEdit {{
    background: {CARD}; color: {INK}; border: 1px solid {LINE}; border-radius: 10px;
    padding: 9px 12px; font-size: 14px; selection-background-color: {ACCENT};
}}
QLineEdit:focus {{ border: 1px solid {ACCENT}; }}
QPushButton#primary {{
    background: {ACCENT}; color: white; border: none; border-radius: 10px;
    padding: 10px; font-family: {fonts.css(fonts.TITLE)}; font-size: 15px; font-weight: normal;
}}
QPushButton#primary:hover {{ background: {ACCENT_DARK}; }}
QPushButton#primary:disabled {{ background: #ecc3d4; }}
QPushButton#link {{
    background: transparent; border: none; color: {MUTED}; font-size: 12px; padding: 2px;
}}
QPushButton#link:hover {{ color: {ACCENT}; }}
QWidget#card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; }}
"""


class HamsterPreview(QWidget):
    """The hamster idling in the launcher, eyes following the cursor."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(150)
        self.renderer = HamsterRenderer()
        self.t, self.blink, self.next_blink = 0.0, 0.0, random.uniform(2, 4)
        self.look = [0.0, 0.0]
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def showEvent(self, e):
        self.timer.start(33)
        super().showEvent(e)

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def _tick(self):
        dt = 0.033
        self.t += dt
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink, self.next_blink = 0.14, random.uniform(2, 5)
        self.blink = max(0.0, self.blink - dt)
        c = self.mapFromGlobal(QCursor.pos())
        vx, vy = c.x() - self.width() / 2, c.y() - (self.height() - 60)
        d = math.hypot(vx, vy)
        k = min(1.0, d / 120)
        target = [vx / max(d, 1) * k, vy / max(d, 1) * k]
        for i in (0, 1):
            self.look[i] += (target[i] - self.look[i]) * 0.2
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        turn = max(-0.6, min(0.6, self.look[0] * 0.6))
        pose = Pose(name="idle", t=self.t, turn=turn, look=tuple(self.look),
                    blink=self.blink > 0, shadow=1.0)
        self.renderer.draw(p, self.width() / 2, self.height() - 14, pose)
        p.end()


class Switch(QWidget):
    """A small iOS-style on/off switch."""
    toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._on = False
        self.setFixedSize(38, 22)
        self.setCursor(Qt.PointingHandCursor)

    def isChecked(self):
        return self._on

    def setChecked(self, on):
        if on != self._on:
            self._on = on
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.setChecked(not self._on)
            self.toggled.emit(self._on)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(ACCENT if self._on else "#ddd3cb"))
        p.drawRoundedRect(QRectF(0, 0, 38, 22), 11, 11)
        p.setBrush(QColor("white"))
        x = 18 if self._on else 2
        p.drawEllipse(QRectF(x, 2, 18, 18))
        p.end()


class LauncherWindow(QWidget):
    name_submitted = Signal(str)        # the user typed a (new) name
    toggle_pet = Signal()               # main button: start or hide the pet
    autostart_toggled = Signal(bool)
    speech_toggled = Signal(bool)
    hide_requested = Signal()           # footer: hide this window, keep the app running
    quit_requested = Signal()           # footer: quit the whole app
    closed = Signal()                   # red X: also only hides the window

    def __init__(self, autostart_supported):
        super().__init__(None, Qt.Window)
        self.setObjectName("launcher")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(STYLE)
        self.setFixedSize(QSize(340, 490))
        self.name = None
        self.pet_visible = False

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 22)
        root.setSpacing(0)
        root.addWidget(HamsterPreview(self))
        root.addSpacing(10)

        self.title = QLabel(objectName="title", alignment=Qt.AlignCenter)
        self.subtitle = QLabel(objectName="subtitle", alignment=Qt.AlignCenter)
        root.addWidget(self.title)
        root.addSpacing(4)
        root.addWidget(self.subtitle)
        root.addSpacing(20)

        self.pages = QStackedWidget()
        root.addWidget(self.pages)
        root.addStretch(1)

        # page 0: choose a name
        name_page = QWidget()
        nl = QVBoxLayout(name_page)
        nl.setContentsMargins(0, 0, 0, 0)
        nl.setSpacing(10)
        self.name_edit = QLineEdit(placeholderText="e.g. Pusia", maxLength=20)
        self.name_edit.textChanged.connect(lambda t: self.name_btn.setEnabled(bool(t.strip())))
        self.name_edit.returnPressed.connect(self._submit_name)
        self.name_btn = QPushButton("Start", objectName="primary", enabled=False)
        self.name_btn.setCursor(Qt.PointingHandCursor)
        self.name_btn.clicked.connect(self._submit_name)
        self.cancel_btn = QPushButton("Cancel", objectName="link")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.show_main)
        nl.addWidget(self.name_edit)
        nl.addWidget(self.name_btn)
        nl.addWidget(self.cancel_btn, alignment=Qt.AlignCenter)
        self.pages.addWidget(name_page)

        # page 1: start the pet
        main_page = QWidget()
        ml = QVBoxLayout(main_page)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(12)
        self.main_btn = QPushButton(objectName="primary")
        self.main_btn.setCursor(Qt.PointingHandCursor)
        self.main_btn.clicked.connect(self.toggle_pet)
        ml.addWidget(self.main_btn)

        # settings card: one row per switch, with thin dividers between them
        self.switch = Switch()
        self.switch.toggled.connect(self.autostart_toggled)
        self.speech_switch = Switch()
        self.speech_switch.toggled.connect(self.speech_toggled)
        rows = [("Speech bubbles", self.speech_switch)]
        if autostart_supported:
            rows.insert(0, ("Launch at login", self.switch))
        card = QWidget(objectName="card")
        card.setAttribute(Qt.WA_StyledBackground)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 4, 12, 4)
        cl.setSpacing(0)
        for i, (label, sw) in enumerate(rows):
            if i:
                line = QWidget(objectName="divider")
                line.setAttribute(Qt.WA_StyledBackground)
                line.setFixedHeight(1)
                cl.addWidget(line)
            row = QHBoxLayout()
            row.setContentsMargins(0, 8, 0, 8)
            row.addWidget(QLabel(label, objectName="switchLabel"))
            row.addStretch(1)
            row.addWidget(sw)
            cl.addLayout(row)
        ml.addWidget(card)

        rename = QPushButton("Rename", objectName="link")
        rename.setCursor(Qt.PointingHandCursor)
        rename.clicked.connect(self._show_rename)
        ml.addWidget(rename, alignment=Qt.AlignCenter)
        self.pages.addWidget(main_page)

        # footer: hiding the window and quitting the app are separate actions
        footer = QHBoxLayout()
        footer.setSpacing(6)
        footer.addStretch(1)
        for text, signal in (("Hide window", self.hide_requested), ("Quit", self.quit_requested)):
            if footer.count() > 1:
                footer.addWidget(QLabel("·", objectName="subtitle"))
            btn = QPushButton(text, objectName="link")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(signal)
            footer.addWidget(btn)
        self.quit_btn = btn
        footer.addStretch(1)
        root.addLayout(footer)

    # --------------------------------------------------------------- state
    def refresh(self, name, pet_visible, autostart_on, speech_on):
        self.name, self.pet_visible = name, pet_visible
        self.switch.setChecked(autostart_on)
        self.speech_switch.setChecked(speech_on)
        self.setWindowTitle(name or "imjustagirl")
        self.quit_btn.setText(f"Quit {name}" if name else "Quit")
        if name is None:
            self._show_first_run()
        elif self.pages.currentIndex() == 1 or not self.isVisible():
            self.show_main()

    def _show_first_run(self):
        self.title.setText("Meet your hamster")
        self.subtitle.setText("Give your pet a name")
        self.name_btn.setText("Start")
        self.cancel_btn.hide()
        self.pages.setCurrentIndex(0)
        self.name_edit.setFocus()

    def _show_rename(self):
        self.title.setText("New name")
        self.subtitle.setText(f"What should {self.name} be called?")
        self.name_edit.setText(self.name or "")
        self.name_edit.selectAll()
        self.name_btn.setText("Save")
        self.cancel_btn.show()
        self.pages.setCurrentIndex(0)
        self.name_edit.setFocus()

    def show_main(self):
        if self.name is None:
            return self._show_first_run()
        self.title.setText(f"Hi, {self.name}!")
        self.subtitle.setText(f"{self.name} is on your desktop" if self.pet_visible
                              else f"{self.name} is waiting to come out")
        self.main_btn.setText(f"Hide {self.name}" if self.pet_visible else f"Start {self.name}")
        self.pages.setCurrentIndex(1)

    def _submit_name(self):
        name = self.name_edit.text().strip()
        if name:
            self.name_submitted.emit(name)

    def closeEvent(self, e):
        e.accept()
        self.closed.emit()
