"""Desktop Hamster: a chomikuj.pl-style hamster that lives on your desktop.

Run this file from PyCharm (or `python main.py`). Stop it with PyCharm's
Stop button, Ctrl+C, or right-click the hamster → "Zakończ (quit)".
"""
import signal
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from hamster.pet import HamsterPet


def hide_dock_icon():
    try:
        import AppKit
        AppKit.NSApplication.sharedApplication().setActivationPolicy_(
            AppKit.NSApplicationActivationPolicyAccessory)
    except Exception:
        pass


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Chomik")
    app.setQuitOnLastWindowClosed(True)
    hide_dock_icon()

    pet = HamsterPet()
    pet.show()
    pet.setup_native()

    # Let Ctrl+C / PyCharm's Stop button (SIGINT/SIGTERM) close the app cleanly.
    def stop(*_):
        print("Chomik idzie spać. Pa pa!")
        app.quit()
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    wake = QTimer()
    wake.timeout.connect(lambda: None)   # gives Python a chance to handle signals
    wake.start(200)

    print("Chomik działa! Stop it with PyCharm's Stop button or Ctrl+C.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
