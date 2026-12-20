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
# macOS: a LaunchAgent plist. Windows: a value under the current user's Run key.
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "imjustagirl"


def autostart_supported():
    return sys.platform == "darwin" or (sys.platform == "win32" and getattr(sys, "frozen", False))


def _launch_command():
    """What starts the app: the packaged executable, or this Python with main.py."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--autostart"]
    return [sys.executable, MAIN_PY, "--autostart"]


def autostart_enabled():
    if sys.platform == "win32":
        if not autostart_supported():
            return False
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                winreg.QueryValueEx(key, RUN_VALUE)
            return True
        except OSError:
            return False
    return autostart_supported() and os.path.exists(AGENT_PATH)


def set_autostart(on):
    """Turn launching at login on or off. Takes effect at the next login, so
    nothing is started right now."""
    if not autostart_supported():
        return
    if sys.platform == "win32":
        _set_autostart_windows(on)
        return
    if on:
        os.makedirs(os.path.dirname(AGENT_PATH), exist_ok=True)
        agent = {
            "Label": AGENT_LABEL,
            "ProgramArguments": _launch_command(),
            "RunAtLoad": True,
            "ProcessType": "Interactive",
        }
        if not getattr(sys, "frozen", False):
            agent["WorkingDirectory"] = PROJECT_DIR
        with open(AGENT_PATH, "wb") as f:
            plistlib.dump(agent, f)
    elif os.path.exists(AGENT_PATH):
        os.remove(AGENT_PATH)


def _set_autostart_windows(on):
    import subprocess
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if on:
            winreg.SetValueEx(key, RUN_VALUE, 0, winreg.REG_SZ, subprocess.list2cmdline(_launch_command()))
        else:
            try:
                winreg.DeleteValue(key, RUN_VALUE)
            except FileNotFoundError:
                pass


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
