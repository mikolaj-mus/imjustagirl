"""imjustagirl: a hamster that lives on your desktop.

Run this file from PyCharm (or `python main.py`): a launcher window opens.
`--autostart` (used by the launch-at-login agent) puts the pet straight on
screen. Quit from the menu bar icon, Ctrl+C, or right-click the hamster.
"""
import signal
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from hamster import settings
from hamster.app import HamsterApp


def hide_dock_icon():
    try:
        import AppKit
        AppKit.NSApplication.sharedApplication().setActivationPolicy_(
            AppKit.NSApplicationActivationPolicyAccessory)
    except Exception:
        pass


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("imjustagirl")
    app.setQuitOnLastWindowClosed(False)   # the menu bar icon keeps it alive
    hide_dock_icon()

    hamster = HamsterApp()
    if "--autostart" in sys.argv and settings.pet_name():
        hamster.show_pet()
    else:
        hamster.open_launcher()

    # Let Ctrl+C / PyCharm's Stop button (SIGINT/SIGTERM) close the app cleanly.
    def stop(*_):
        app.quit()
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    wake = QTimer()
    wake.timeout.connect(lambda: None)   # gives Python a chance to handle signals
    wake.start(200)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
