"""The open windows on Windows, so the hamster can walk on top of them.

The Windows counterpart of the Quartz window list in pet.py. Uses ctypes only.
"""
import ctypes
import os
import sys
from ctypes import wintypes

from PySide6.QtGui import QGuiApplication

if sys.platform == "win32":
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    dwmapi = ctypes.WinDLL("dwmapi")

    GWL_STYLE, GWL_EXSTYLE, GW_OWNER = -16, -20, 4
    WS_EX_TOOLWINDOW, WS_EX_APPWINDOW, WS_EX_NOACTIVATE = 0x80, 0x40000, 0x08000000
    WS_CHILD = 0x40000000
    DWMWA_EXTENDED_FRAME_BOUNDS, DWMWA_CLOAKED = 9, 14
    SKIP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}

    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindow.restype = wintypes.HWND
    user32.GetWindow.argtypes = [wintypes.HWND, ctypes.c_uint]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                             ctypes.c_void_p, wintypes.DWORD]


def _is_app_window(hwnd):
    """Roughly the windows Alt+Tab shows: visible, normal, not hidden by the system."""
    if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    if style & WS_CHILD or ex & WS_EX_TOOLWINDOW or ex & WS_EX_NOACTIVATE:
        return False
    if user32.GetWindow(hwnd, GW_OWNER) and not ex & WS_EX_APPWINDOW:
        return False
    if user32.GetWindowTextLengthW(hwnd) == 0:
        return False
    cls = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, cls, 64)
    if cls.value in SKIP_CLASSES:
        return False
    cloaked = wintypes.DWORD(0)   # windows on other virtual desktops, suspended UWP apps
    dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
    return not cloaked.value


def _bounds(hwnd):
    """The visible frame in physical pixels (without the invisible resize border)."""
    r = wintypes.RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                    ctypes.byref(r), ctypes.sizeof(r)) != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
    return r.left, r.top, r.right, r.bottom


def _screens():
    """(native rect, logical origin, scale) per screen. Qt keeps each screen's
    top-left corner at its native position and scales sizes by the DPI."""
    out = []
    for s in QGuiApplication.screens():
        g, dpr = s.geometry(), s.devicePixelRatio()
        x, y = g.x(), g.y()
        out.append(((x, y, x + g.width() * dpr, y + g.height() * dpr), (x, y), dpr))
    return out


def _to_logical(x0, y0, x1, y1, screens):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for (sx0, sy0, sx1, sy1), (ox, oy), dpr in screens:
        if sx0 <= cx < sx1 and sy0 <= cy < sy1:
            return (ox + (x0 - ox) / dpr, oy + (y0 - oy) / dpr,
                    ox + (x1 - ox) / dpr, oy + (y1 - oy) / dpr)
    return None   # centre off every screen


def list_windows():
    """Top-level app windows, front to back, as (x, y, width, height, id) in Qt's
    logical coordinates. Our own windows are left out."""
    me = os.getpid()
    hwnds = []

    def collect(hwnd, _):
        hwnds.append(hwnd)
        return True

    user32.EnumWindows(EnumWindowsProc(collect), 0)   # already front to back
    screens = _screens()
    result = []
    for hwnd in hwnds:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == me or not _is_app_window(hwnd):
            continue
        b = _bounds(hwnd)
        if not b:
            continue
        rect = _to_logical(*b, screens)
        if not rect:
            continue
        x0, y0, x1, y1 = rect
        result.append((x0, y0, x1 - x0, y1 - y0, int(hwnd)))
    return result
