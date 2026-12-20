"""Render the website's hamster sprite sheets with the app's own renderer.

Run from the project root:  .venv/bin/python tools/render_sprites.py
Writes website/sprites/{walk,walkLeft,eat,sleep}.webp and website/favicon.png, then
prints the sheet layout that website/hamster.js expects.
"""
import json
import math
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from hamster.renderer import HamsterRenderer, Pose  # noqa: E402

FRAME_W, FRAME_H = 160, 150     # logical size of one frame (CSS px)
GROUND = 140                    # feet line inside a frame
SCALE = 1.5                     # pixel density of the sheets
COLS = 10                       # frames per row (WebP is limited to 16383 px a side)
OUT = os.path.join(ROOT, "website", "sprites")

# name -> (pose name, turn, loop seconds, frame count); loops chosen to be seamless
ANIMS = {
    "walk": ("walk", 1.0, 4 * math.pi / 11, 28),   # two bow-wobble periods
    # walking left is drawn, not mirrored, so the bow stays on the same ear
    "walkLeft": ("walk", -1.0, 4 * math.pi / 11, 28),
    "eat": ("eat", 0.0, 2 * math.pi, 75),          # every eat term is sin(k*t), k whole
    "sleep": ("sleep", 0.0, 20 / 3, 80),           # three "z" cycles
}


def render_sheet(renderer, pose_name, turn, loop, n):
    fw, fh = int(FRAME_W * SCALE), int(FRAME_H * SCALE)
    rows = math.ceil(n / COLS)
    img = QImage(fw * min(n, COLS), fh * rows, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    for i in range(n):
        p.save()
        p.translate((i % COLS) * fw, (i // COLS) * fh)
        p.scale(SCALE, SCALE)
        p.setClipRect(0, 0, FRAME_W, FRAME_H)
        renderer.draw(p, FRAME_W / 2, GROUND, Pose(name=pose_name, t=i * loop / n, turn=turn,
                                                   look=(0.0, 0.0), shadow=1.0))
        p.restore()
    p.end()
    return img


def main():
    app = QApplication(sys.argv)  # noqa: F841 (needed for fonts and pixmaps)
    from hamster.app import hamster_icon
    os.makedirs(OUT, exist_ok=True)
    renderer = HamsterRenderer()
    layout = {"frameW": FRAME_W, "frameH": FRAME_H, "cols": COLS, "anims": {}}
    for name, (pose, turn, loop, n) in ANIMS.items():
        img = render_sheet(renderer, pose, turn, loop, n)
        path = os.path.join(OUT, f"{name}.webp")
        if not img.save(path, "WEBP", 90):
            raise SystemExit(f"could not write {path}")
        layout["anims"][name] = {"frames": n, "fps": round(n / loop, 3)}
        print(f"{name}: {n} frames, {img.width()}x{img.height()}, {os.path.getsize(path) // 1024} KB")
    hamster_icon(64).pixmap(64).save(os.path.join(ROOT, "website", "favicon.png"))
    print(json.dumps(layout))


if __name__ == "__main__":
    main()
