"""Ties the pet, the launcher window and the menu bar icon together."""
from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QAction, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from . import settings
from .launcher import LauncherWindow
from .pet import HamsterPet
from .renderer import HamsterRenderer, Pose


def hamster_icon(size=64):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100, size / 100)
    HamsterRenderer().draw(p, 50, 97, Pose(name="idle", shadow=0.0))
    p.end()
    return QIcon(pm)


class HamsterApp(QObject):
    def __init__(self):
        super().__init__()
        settings.migrate_legacy()
        self.pet = HamsterPet()
        self.pet.visibility_changed.connect(lambda _: self.refresh())
        self.native_done = False

        self.launcher = LauncherWindow(settings.autostart_supported())
        self.launcher.name_submitted.connect(self._on_name)
        self.launcher.toggle_pet.connect(self.toggle_pet)
        self.launcher.autostart_toggled.connect(self._set_autostart)
        self.launcher.speech_toggled.connect(self._set_speech)
        self.pet.speech_toggled.connect(self._set_speech)
        self.launcher.hide_requested.connect(self.hide_launcher)
        self.launcher.quit_requested.connect(QGuiApplication.quit)
        self.launcher.closed.connect(self.refresh)   # the red X only hides the window

        icon = hamster_icon()
        self.launcher.setWindowIcon(icon)
        self.tray = QSystemTrayIcon(icon, self)
        self.menu = QMenu()
        self.act_pet = self.menu.addAction("", self.toggle_pet)
        self.act_auto = QAction("Launch at login", self.menu, checkable=True)
        self.act_auto.toggled.connect(self._set_autostart)
        if settings.autostart_supported():
            self.menu.addAction(self.act_auto)
        self.act_speech = QAction("Speech bubbles", self.menu, checkable=True)
        self.act_speech.toggled.connect(self._set_speech)
        self.menu.addAction(self.act_speech)
        self.act_launcher = self.menu.addAction("Open launcher", self.toggle_launcher)
        self.menu.addSeparator()
        self.act_quit = self.menu.addAction("Quit", QGuiApplication.quit)
        self.menu.aboutToShow.connect(self.refresh)
        self.tray.setContextMenu(self.menu)
        self.tray.show()
        self.refresh()

    # ---------------------------------------------------------------- state
    def refresh(self):
        name = settings.pet_name()
        shown = self.pet.isVisible()
        auto = settings.autostart_enabled()
        speech = settings.speech_enabled()
        label = name or "hamster"
        self.act_pet.setText(f"Hide {label}" if shown else f"Show {label}")
        self.act_pet.setEnabled(name is not None)
        self.act_auto.blockSignals(True)
        self.act_auto.setChecked(auto)
        self.act_auto.blockSignals(False)
        self.act_speech.blockSignals(True)
        self.act_speech.setChecked(speech)
        self.act_speech.blockSignals(False)
        self.pet.speech_enabled = speech
        self.act_launcher.setText("Hide launcher" if self.launcher.isVisible() else "Open launcher")
        self.tray.setToolTip(name or "imjustagirl")
        self.pet.setWindowTitle(name or "imjustagirl")
        self.pet.pet_name = name
        self.act_quit.setText(f"Quit {name}" if name else "Quit")
        self.launcher.refresh(name, shown, auto, speech)

    def _on_name(self, name):
        first_run = settings.pet_name() is None
        settings.set_pet_name(name)
        self.refresh()
        self.launcher.show_main()
        if first_run:
            self.show_pet()

    def _set_autostart(self, on):
        try:
            settings.set_autostart(on)
        except OSError as err:
            print(f"Could not change launch at login: {err}")
        self.refresh()

    def _set_speech(self, on):
        settings.set_speech_enabled(on)
        if not on:
            self.pet.bubble = None      # hide what it's saying right now
            self.pet.update()
        self.refresh()

    # -------------------------------------------------------------- actions
    def show_pet(self):
        self.pet.show()
        if not self.native_done:
            self.pet.setup_native()
            self.native_done = True

    def hide_pet(self):
        self.pet.hide()

    def toggle_pet(self):
        if self.pet.isVisible():
            self.hide_pet()
        elif settings.pet_name():
            self.show_pet()

    def toggle_launcher(self):
        if self.launcher.isVisible():
            self.hide_launcher()
        else:
            self.open_launcher()

    def hide_launcher(self):
        self.launcher.hide()
        self.refresh()

    def open_launcher(self):
        self.refresh()
        self.launcher.show()
        self.launcher.raise_()
        self.launcher.activateWindow()
        try:   # an app without a Dock icon is not brought to the front by itself
            import AppKit
            AppKit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        except Exception:
            pass
