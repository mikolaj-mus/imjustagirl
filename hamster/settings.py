"""Saved preferences (the pet's name) and the macOS launch-at-login agent."""
import os
import plistlib
import sys

from PySide6.QtCore import QSettings

AGENT_LABEL = "com.imjustagirl.app"
AGENT_PATH = os.path.expanduser(f"~/Library/LaunchAgents/{AGENT_LABEL}.plist")
# identifiers used before the app was renamed to imjustagirl
LEGACY_SETTINGS = ("DesktopHamster", "Chomik")
LEGACY_AGENT_PATH = os.path.expanduser("~/Library/LaunchAgents/com.desktophamster.chomik.plist")
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN_PY = os.path.join(PROJECT_DIR, "main.py")


def _settings():
    return QSettings("imjustagirl", "imjustagirl")


def pet_name():
    name = _settings().value("pet/name", "")
    return str(name).strip() or None


def set_pet_name(name):
    s = _settings()
    s.setValue("pet/name", name.strip())
    s.sync()


def speech_enabled():
    return str(_settings().value("pet/speech", "true")).lower() in ("true", "1")


def set_speech_enabled(on):
    s = _settings()
    s.setValue("pet/speech", bool(on))
    s.sync()


# ------------------------------------------------------------ launch at login
def autostart_supported():
    return sys.platform == "darwin"


def autostart_enabled():
    return autostart_supported() and os.path.exists(AGENT_PATH)


def set_autostart(on):
    """Write or remove the LaunchAgent. launchd reads it at the next login, so
    nothing is started right now."""
    if not autostart_supported():
        return
    if on:
        os.makedirs(os.path.dirname(AGENT_PATH), exist_ok=True)
        agent = {
            "Label": AGENT_LABEL,
            "ProgramArguments": [sys.executable, MAIN_PY, "--autostart"],
            "WorkingDirectory": PROJECT_DIR,
            "RunAtLoad": True,
            "ProcessType": "Interactive",
        }
        with open(AGENT_PATH, "wb") as f:
            plistlib.dump(agent, f)
    elif os.path.exists(AGENT_PATH):
        os.remove(AGENT_PATH)


# ------------------------------------------------------------------ migration
def migrate_legacy():
    """Carry the pet's name and launch-at-login over from the app's old name."""
    try:
        old = QSettings(*LEGACY_SETTINGS)
        if old.allKeys():
            name = str(old.value("pet/name", "")).strip()
            if name and pet_name() is None:
                set_pet_name(name)
            old.clear()
            old.sync()
    except Exception as err:
        print(f"Could not migrate old settings: {err}")
    try:
        if autostart_supported() and os.path.exists(LEGACY_AGENT_PATH):
            set_autostart(True)
            os.remove(LEGACY_AGENT_PATH)
    except Exception as err:
        print(f"Could not migrate launch at login: {err}")
