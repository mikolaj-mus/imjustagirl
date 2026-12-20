# PyInstaller spec for the app on macOS and Windows.
# Build with tools/build_macos.sh or tools/build_windows.ps1.
import re
import sys

MAC = sys.platform == "darwin"

VERSION = re.search(r'__version__ = "(.+?)"', open("hamster/__init__.py").read()).group(1)

# Qt parts the app never uses; leaving them out keeps the download small.
UNUSED = [
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
    "PySide6.QtWebChannel", "PySide6.QtWebSockets", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.QtQuick3D",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DExtras", "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic", "PySide6.Qt3DAnimation", "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtGraphs", "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtPositioning",
    "PySide6.QtLocation", "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtSql",
    "PySide6.QtTest", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets", "PySide6.QtSvg", "PySide6.QtSvgWidgets", "PySide6.QtNetwork",
    "PySide6.QtRemoteObjects", "PySide6.QtScxml", "PySide6.QtSpatialAudio",
    "PySide6.QtTextToSpeech", "PySide6.QtHttpServer", "PySide6.QtVirtualKeyboard",
    "tkinter", "unittest",
]

a = Analysis(
    ["main.py"],
    hiddenimports=["AppKit", "Quartz", "objc"] if MAC else [],
    excludes=UNUSED,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="imjustagirl",
    console=False,
    icon=None if MAC else "build/icon.ico",
)
coll = COLLECT(exe, a.binaries, a.datas, name="imjustagirl")
if MAC:
    app = BUNDLE(
        coll,
        name="imjustagirl.app",
        icon="build/icon.icns",
        bundle_identifier="com.imjustagirl.app",
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": "imjustagirl",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "LSUIElement": True,              # menu bar app, no Dock icon
            "LSMinimumSystemVersion": "12.0",
            "NSHighResolutionCapable": True,
        },
    )
