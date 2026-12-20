"""Draw the app icons (build/icon.icns for macOS, build/icon.ico for Windows)
with the app's own hamster renderer.

Run from the project root:  .venv/bin/python tools/make_icon.py
"""
import os
import shutil
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from hamster.renderer import HamsterRenderer, Pose  # noqa: E402

BUILD = os.path.join(ROOT, "build")
ICONSET = os.path.join(BUILD, "icon.iconset")
# iconutil's file names -> pixel size
SIZES = {f"icon_{s}x{s}{'@2x' if k == 2 else ''}.png": s * k
         for s in (16, 32, 128, 256, 512) for k in (1, 2)}


def render(px):
    img = QImage(px, px, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(px / 100, px / 100)
    # a soft rounded tile, macOS style (about 80% of the canvas)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#fdf1f6"))
    p.drawRoundedRect(QRectF(10, 10, 80, 80), 18, 18)
    p.translate(50, 50)
    p.scale(0.72, 0.72)
    HamsterRenderer().draw(p, 0, 46, Pose(name="idle", shadow=0.0))
    p.end()
    return img


def main():
    QApplication(sys.argv)
    shutil.rmtree(ICONSET, ignore_errors=True)
    os.makedirs(ICONSET)
    for name, px in SIZES.items():
        render(px).save(os.path.join(ICONSET, name))
    from PIL import Image
    big = os.path.join(BUILD, "icon-256.png")
    render(256).save(big)
    Image.open(big).save(os.path.join(BUILD, "icon.ico"),
                         sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    print("wrote build/icon.ico")
    if sys.platform == "darwin":
        subprocess.run(["iconutil", "-c", "icns", ICONSET, "-o", os.path.join(BUILD, "icon.icns")],
                       check=True)
        print("wrote build/icon.icns")


if __name__ == "__main__":
    main()
