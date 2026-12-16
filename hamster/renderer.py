"""Procedural, 3D-shaded hamster drawn with QPainter.

The look is based on hamster.webp: a round grey dwarf hamster with white
cheeks/belly, huge glossy black eyes, a pink nose and a pink bow.
"""
import math
import random
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter,
                           QPainterPath, QPen, QRadialGradient)


def _c(hex_or_rgb, a=255):
    col = QColor(hex_or_rgb) if isinstance(hex_or_rgb, str) else QColor(*hex_or_rgb)
    col.setAlpha(a)
    return col


def _radial(center, radius, stops, focal=None):
    g = QRadialGradient(center, radius, focal if focal is not None else center)
    for pos, col in stops:
        g.setColorAt(pos, col)
    return QBrush(g)


@dataclass
class Pose:
    name: str = "idle"          # walk idle sleep eat wave happy scared drag jump fall land
    t: float = 0.0              # animation time in seconds
    turn: float = 0.0           # -1 (looking left) .. 1 (looking right)
    look: tuple = (0.0, 0.0)    # eye direction, each in -1..1
    blink: bool = False
    shadow: float = 1.0         # 0..1 ground shadow opacity
    extras: dict = field(default_factory=dict)


class HamsterRenderer:
    def __init__(self, radius=38.0):
        self.R = radius
        rnd = random.Random(7)
        # Fur strokes in unit-ellipse coordinates (x, y, angle, length, light?)
        self.fur = []
        while len(self.fur) < 320:
            x, y = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
            if x * x + y * y > 0.97:
                continue
            ang = math.atan2(y, x) + rnd.uniform(-0.5, 0.5)
            self.fur.append((x, y, ang, rnd.uniform(0.04, 0.08), rnd.random() < 0.55))
        # Fluff sticking out of the silhouette
        self.fluff = [(i / 90 * 2 * math.pi + rnd.uniform(-0.03, 0.03),
                       rnd.uniform(0.02, 0.055)) for i in range(70)]

    # ------------------------------------------------------------------ main
    def draw(self, p: QPainter, cx: float, gy: float, pose: Pose):
        """Draw the hamster with its feet on ground line `gy`, centred at `cx`."""
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        R, t, name = self.R, pose.t, pose.name

        bw, bh, lift = R * 1.12, R * 1.0, 0.0
        if name == "walk":
            lift = abs(math.sin(t * 11)) * 3.0
            bh *= 1 - 0.02 * math.sin(t * 22)
        elif name in ("idle", "wave", "eat"):
            bh *= 1 + 0.015 * math.sin(t * 3)
        elif name == "sleep":
            bw *= 1.12
            bh *= 0.84 + 0.02 * math.sin(t * 1.8)
        elif name == "happy":
            lift = abs(math.sin(t * 9)) * 9
            bh *= 1 - 0.05 * math.cos(t * 18)
        elif name == "scared":
            bw *= 0.93
            bh *= 1.1
            cx += math.sin(t * 60) * 1.5
        elif name in ("drag", "fall", "jump"):
            bw *= 0.92
            bh *= 1.1
            lift = 10
        elif name == "land":
            bw *= 1.12
            bh *= 0.86

        cy = gy - bh - lift - 4
        fs = pose.turn * bw * 0.16      # how far facial features shift sideways

        if pose.shadow > 0.01:
            self._shadow(p, cx, gy, bw, pose.shadow * (1 - lift / 40))
        self._feet(p, cx, cy, gy, bw, bh, pose, behind=True)
        self._ears(p, cx, cy, bw, bh, fs)
        body = self._body(p, cx, cy, bw, bh, fs, pose)
        self._paws(p, cx, cy, bw, bh, fs, pose)
        self._feet(p, cx, cy, gy, bw, bh, pose, behind=False)
        self._face(p, cx, cy, bw, bh, fs, pose)
        if name == "eat":
            self._eat_seed(p, cx, cy, bh, fs, t)
        self._bow(p, cx + bw * 0.6 + fs * 0.6, cy - bh * 0.9, R * 0.34, t, name)
        self._extras(p, cx, cy, bw, bh, pose)
        p.restore()
        return body

    # ----------------------------------------------------------------- parts
    def _shadow(self, p, cx, gy, bw, alpha):
        alpha = max(0.0, min(1.0, alpha))
        rect = QRectF(cx - bw, gy - 7, bw * 2, 14)
        p.setPen(Qt.NoPen)
        p.setBrush(_radial(QPointF(cx, gy), bw,
                           [(0, _c((0, 0, 0), int(110 * alpha))), (1, _c((0, 0, 0), 0))]))
        p.drawEllipse(rect)

    def _ears(self, p, cx, cy, bw, bh, fs):
        R = self.R
        for side in (-1, 1):
            ex, ey = cx + side * bw * 0.6 + fs * 0.5, cy - bh * 0.78
            r = R * 0.24
            p.setPen(Qt.NoPen)
            p.setBrush(_radial(QPointF(ex - r * 0.3, ey - r * 0.4), r * 1.4,
                               [(0, _c("#c9c4c1")), (0.6, _c("#8d8886")), (1, _c("#5a5554"))]))
            p.drawEllipse(QPointF(ex, ey), r, r * 1.05)
            p.setBrush(_radial(QPointF(ex, ey - r * 0.1), r * 0.7,
                               [(0, _c("#f0b9bc")), (1, _c("#b8787e"))]))
            p.drawEllipse(QPointF(ex + side * r * 0.05, ey - r * 0.05), r * 0.6, r * 0.65)

    def _body(self, p, cx, cy, bw, bh, fs, pose):
        path = QPainterPath()
        path.addEllipse(QPointF(cx, cy), bw, bh)

        # fluffy silhouette
        p.setPen(QPen(_c("#9b9694", 150), 1.3, Qt.SolidLine, Qt.RoundCap))
        for ang, ln in self.fluff:
            ca, sa = math.cos(ang), math.sin(ang)
            x0, y0 = cx + ca * bw * 0.97, cy + sa * bh * 0.97
            p.drawLine(QPointF(x0, y0), QPointF(x0 + ca * bw * ln, y0 + sa * bh * ln))

        # main volume, lit from the top-left
        p.setPen(Qt.NoPen)
        p.setBrush(_radial(QPointF(cx - bw * 0.15, cy - bh * 0.2), bw * 1.35,
                           [(0, _c("#d6d1ce")), (0.4, _c("#a9a4a1")),
                            (0.75, _c("#7f7a78")), (1, _c("#4a4645"))],
                           focal=QPointF(cx - bw * 0.35, cy - bh * 0.5)))
        p.drawPath(path)

        p.save()
        p.setClipPath(path)
        # darker crown (as in the photo)
        p.setBrush(_radial(QPointF(cx + fs * 0.4, cy - bh * 0.85), bw * 0.75,
                           [(0, _c("#4e4947", 150)), (1, _c("#4e4947", 0))]))
        p.drawEllipse(QPointF(cx + fs * 0.4, cy - bh * 0.85), bw * 0.75, bh * 0.5)
        # white belly / muzzle
        puff = 1.25 if pose.name == "eat" else 1.0
        p.setBrush(_radial(QPointF(cx + fs * 0.6, cy + bh * 0.45), bw * 0.8,
                           [(0, _c("#f4f1ee", 240)), (0.6, _c("#e6e2df", 170)), (1, _c("#e6e2df", 0))]))
        p.drawEllipse(QPointF(cx + fs * 0.6, cy + bh * 0.45), bw * 0.85, bh * 0.65)
        for side in (-1, 1):
            chx, chy = cx + side * bw * 0.5 + fs, cy + bh * 0.2
            r = bw * 0.33 * puff
            p.setBrush(_radial(QPointF(chx, chy), r,
                               [(0, _c("#f6f3f0", 230)), (1, _c("#f6f3f0", 0))]))
            p.drawEllipse(QPointF(chx, chy), r, r * 0.9)
        # fur texture
        for x, y, ang, ln, light in self.fur:
            px, py = cx + x * bw, cy + y * bh
            col = _c((255, 255, 255), 28) if light else _c((40, 34, 32), 24)
            p.setPen(QPen(col, 1.1, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(px, py),
                       QPointF(px + math.cos(ang) * ln * bw, py + math.sin(ang) * ln * bh))
        # ambient occlusion at the bottom + rim light on the right
        p.setPen(Qt.NoPen)
        g = QLinearGradient(QPointF(cx, cy + bh * 0.3), QPointF(cx, cy + bh))
        g.setColorAt(0, _c((30, 25, 25), 0))
        g.setColorAt(1, _c((30, 25, 25), 110))
        p.setBrush(QBrush(g))
        p.drawRect(QRectF(cx - bw, cy, bw * 2, bh))
        p.setBrush(_radial(QPointF(cx + bw * 0.95, cy - bh * 0.1), bw * 0.5,
                           [(0, _c((255, 255, 255), 50)), (1, _c((255, 255, 255), 0))]))
        p.drawEllipse(QPointF(cx + bw * 0.95, cy - bh * 0.1), bw * 0.5, bh * 0.6)
        p.restore()
        return path

    def _foot(self, p, x, y, r):
        p.setPen(Qt.NoPen)
        p.setBrush(_radial(QPointF(x - r * 0.3, y - r * 0.4), r * 1.3,
                           [(0, _c("#f9d3d3")), (0.7, _c("#e3a3a7")), (1, _c("#b97479"))]))
        p.drawEllipse(QPointF(x, y), r, r * 0.55)
        p.setPen(QPen(_c("#b06b70", 160), 0.9))
        for k in (-0.4, 0, 0.4):
            p.drawLine(QPointF(x + k * r, y - r * 0.1), QPointF(x + k * r * 1.1, y + r * 0.4))

    def _feet(self, p, cx, cy, gy, bw, bh, pose, behind):
        R, t, name = self.R, pose.t, pose.name
        r = R * 0.2
        if name in ("drag", "fall", "jump"):
            if behind:
                return
            for side in (-1, 1):
                wig = math.sin(t * 25 + side) * 4 if name == "drag" else side * 2
                self._foot(p, cx + side * bw * 0.35 + wig, cy + bh * 0.98 + abs(wig) * 0.5, r)
            return
        if name == "sleep":
            if not behind:
                for side in (-1, 1):
                    self._foot(p, cx + side * bw * 0.7, gy - 4, r * 0.9)
            return
        for side in (-1, 1):
            dx, dy = 0.0, 0.0
            if name == "walk":
                ph = math.sin(t * 11 + (0 if side < 0 else math.pi))
                dx, dy = ph * 5, max(0.0, ph) * -3
            if not behind:  # only two feet: no rear feet peeking out
                self._foot(p, cx + side * bw * 0.3 + dx + pose.turn * 4, gy - 4 + dy, r)

    def _paw(self, p, x, y, r):
        p.setPen(Qt.NoPen)
        p.setBrush(_radial(QPointF(x - r * 0.3, y - r * 0.3), r * 1.4,
                           [(0, _c("#fbd8d8")), (1, _c("#c98488"))]))
        p.drawEllipse(QPointF(x, y), r, r * 0.85)

    def _paws(self, p, cx, cy, bw, bh, fs, pose):
        R, t, name = self.R, pose.t, pose.name
        r = R * 0.11
        if name == "sleep":
            return
        if name == "eat":   # drawn after the face, see _eat_seed
            return
        if name == "wave":
            sh = QPointF(cx + bw * 0.75, cy + bh * 0.15)
            pw = QPointF(cx + bw * 1.08 + math.sin(t * 12) * 5, cy - bh * 0.35)
            p.setPen(QPen(_c("#8f8a88"), R * 0.2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(sh, pw)
            self._paw(p, pw.x(), pw.y(), r * 1.1)
            self._paw(p, cx - bw * 0.22 + fs, cy + bh * 0.6, r)
            return
        if name in ("drag", "fall", "jump", "scared"):
            for side in (-1, 1):
                wig = math.sin(t * 22 + side * 1.3) * 3
                self._paw(p, cx + side * bw * 0.45 + fs, cy + bh * 0.35 + wig, r)
            return
        for side in (-1, 1):
            self._paw(p, cx + side * bw * 0.2 + fs, cy + bh * 0.62, r)

    def _eat_seed(self, p, cx, cy, bh, fs, t):
        """Seed held up to the mouth with both paws, below the nose, nibbled."""
        R = self.R
        chew = math.sin(t * 20) * 1.2
        nx, ny = cx + fs * 1.25, cy + bh * 0.3 + chew
        bob = math.sin(t * 14) * 1.0
        sx, sy = nx, ny + R * 0.3 + bob
        self._seed(p, sx, sy, R * 0.17, 75 + math.sin(t * 3) * 10)
        r = R * 0.11
        self._paw(p, sx - R * 0.2, sy + R * 0.04, r)
        self._paw(p, sx + R * 0.2, sy + R * 0.04, r)

    def _seed(self, p, x, y, r, angle):
        p.save()
        p.translate(x, y)
        p.rotate(angle)
        p.setPen(QPen(_c("#1d1b1a"), 0.8))
        p.setBrush(_radial(QPointF(-r * 0.3, -r * 0.6), r * 1.8,
                           [(0, _c("#5d5856")), (1, _c("#191716"))]))
        p.drawEllipse(QPointF(0, 0), r * 0.6, r * 1.15)
        p.setPen(QPen(_c("#e8e4e0", 200), 1.0))
        for k in (-0.25, 0.25):
            p.drawLine(QPointF(k * r, -r * 0.9), QPointF(k * r, r * 0.9))
        p.restore()

    def _face(self, p, cx, cy, bw, bh, fs, pose):
        R, t, name = self.R, pose.t, pose.name
        lx, ly = pose.look
        closed = pose.blink or name == "sleep"
        happy = name == "happy"
        scale = 1.15 if name == "scared" else 1.0
        rx, ry = R * 0.31 * scale, R * 0.33 * scale
        eye_y = cy - bh * 0.1

        for side in (-1, 1):
            ex = cx + side * bw * 0.42 + fs * (1.0 + 0.25 * side * pose.turn)
            ex += lx * R * 0.04
            ey = eye_y + ly * R * 0.03
            # soft dark socket
            p.setPen(Qt.NoPen)
            p.setBrush(_radial(QPointF(ex, ey), rx * 1.45,
                               [(0.6, _c((45, 40, 40), 120)), (1, _c((45, 40, 40), 0))]))
            p.drawEllipse(QPointF(ex, ey), rx * 1.45, ry * 1.4)
            if closed or happy:
                path = QPainterPath(QPointF(ex - rx * 0.8, ey))
                bend = -ry * 0.7 if happy else ry * 0.55
                path.quadTo(QPointF(ex, ey + bend), QPointF(ex + rx * 0.8, ey))
                p.setPen(QPen(_c("#231f1f"), 2.4, Qt.SolidLine, Qt.RoundCap))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
                continue
            # glossy black eyeball
            p.setBrush(_radial(QPointF(ex, ey), rx * 1.1,
                               [(0, _c("#34343c")), (0.55, _c("#0d0d10")), (1, _c("#000000"))],
                               focal=QPointF(ex + lx * rx * 0.4, ey + ly * ry * 0.4 + ry * 0.2)))
            p.drawEllipse(QPointF(ex, ey), rx, ry)
            # subtle reflection of the environment on the lower half
            p.setBrush(_radial(QPointF(ex, ey + ry * 0.55), rx * 0.7,
                               [(0, _c((200, 200, 220), 55)), (1, _c((200, 200, 220), 0))]))
            p.drawEllipse(QPointF(ex, ey + ry * 0.5), rx * 0.7, ry * 0.35)
            # specular highlights
            hs = 0.75 if name == "scared" else 1.0
            p.setBrush(_c("#ffffff", 245))
            p.drawEllipse(QPointF(ex - rx * 0.32 + lx * rx * 0.18, ey - ry * 0.33 + ly * ry * 0.12),
                          rx * 0.27 * hs, ry * 0.25 * hs)
            p.setBrush(_c("#ffffff", 210))
            p.drawEllipse(QPointF(ex + rx * 0.38 + lx * rx * 0.1, ey + ry * 0.3 + ly * ry * 0.08),
                          rx * 0.1, ry * 0.1)

        # nose + mouth
        chew = math.sin(t * 20) * 1.2 if name == "eat" else math.sin(t * 6) * 0.4
        nx, ny = cx + fs * 1.25, cy + bh * 0.3 + chew
        p.setPen(Qt.NoPen)
        p.setBrush(_radial(QPointF(nx - R * 0.03, ny - R * 0.03), R * 0.14,
                           [(0, _c("#f7c9c9")), (0.7, _c("#d99a9c")), (1, _c("#a8676c"))]))
        nose = QPainterPath()
        nose.moveTo(nx - R * 0.09, ny - R * 0.04)
        nose.quadTo(nx, ny - R * 0.09, nx + R * 0.09, ny - R * 0.04)
        nose.quadTo(nx + R * 0.05, ny + R * 0.07, nx, ny + R * 0.07)
        nose.quadTo(nx - R * 0.05, ny + R * 0.07, nx - R * 0.09, ny - R * 0.04)
        p.drawPath(nose)
        p.setBrush(_c("#ffffff", 170))
        p.drawEllipse(QPointF(nx - R * 0.03, ny - R * 0.03), R * 0.025, R * 0.018)

        p.setPen(QPen(_c("#8a5b5e", 200), 1.2, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        mouth = QPainterPath(QPointF(nx, ny + R * 0.07))
        mouth.lineTo(nx, ny + R * 0.13)
        mouth.moveTo(nx - R * 0.1, ny + R * 0.13)
        mouth.quadTo(nx - R * 0.05, ny + R * 0.19, nx, ny + R * 0.13)
        mouth.quadTo(nx + R * 0.05, ny + R * 0.19, nx + R * 0.1, ny + R * 0.13)
        p.drawPath(mouth)
        if name == "scared":
            p.setBrush(_c("#5a2a2e"))
            p.drawEllipse(QPointF(nx, ny + R * 0.2), R * 0.04, R * 0.05)

        # whiskers
        p.setPen(QPen(_c((255, 255, 255), 120), 0.8))
        for side in (-1, 1):
            for k, a in enumerate((-0.18, 0.0, 0.18)):
                x0, y0 = nx + side * R * 0.16, ny + R * 0.03 + k * 2
                p.drawLine(QPointF(x0, y0),
                           QPointF(x0 + side * R * 0.5, y0 + a * R * 0.8 + chew * 0.5))

    def _bow(self, p, x, y, s, t, name):
        p.save()
        p.translate(x, y)
        wobble = math.sin(t * 11) * 4 if name in ("walk", "happy") else 0
        p.rotate(-14 + wobble)
        dark = _c("#c23a73")
        # tails
        for side in (-1, 1):
            tail = QPainterPath(QPointF(0, s * 0.1))
            tail.cubicTo(side * s * 0.25, s * 0.5, side * s * 0.4, s * 0.9, side * s * 0.55, s * 1.15)
            tail.lineTo(side * s * 0.25, s * 1.0)
            tail.lineTo(side * s * 0.05, s * 1.2)
            tail.cubicTo(side * s * 0.05, s * 0.8, side * s * 0.0, s * 0.45, 0, s * 0.1)
            p.setPen(QPen(dark, 0.8))
            p.setBrush(_radial(QPointF(side * s * 0.2, s * 0.4), s,
                               [(0, _c("#ff9cc6")), (1, _c("#d9447f"))]))
            p.drawPath(tail)
        # loops
        for side in (-1, 1):
            loop = QPainterPath(QPointF(0, 0))
            loop.cubicTo(side * s * 0.5, -s * 0.95, side * s * 1.3, -s * 0.65, side * s * 1.2, -s * 0.05)
            loop.cubicTo(side * s * 1.15, s * 0.5, side * s * 0.45, s * 0.45, 0, 0)
            p.setPen(QPen(dark, 0.9))
            p.setBrush(_radial(QPointF(side * s * 0.65, -s * 0.15), s * 0.95,
                               [(0, _c("#ffc6de")), (0.55, _c("#ff86b7")), (1, _c("#d6457f"))],
                               focal=QPointF(side * s * 0.5, -s * 0.45)))
            p.drawPath(loop)
            fold = QPainterPath(QPointF(side * s * 0.25, -s * 0.05))
            fold.quadTo(side * s * 0.7, -s * 0.2, side * s * 0.95, -s * 0.05)
            p.setPen(QPen(_c("#c23a73", 150), 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawPath(fold)
        # knot
        p.setPen(QPen(dark, 0.8))
        p.setBrush(_radial(QPointF(-s * 0.08, -s * 0.12), s * 0.4,
                           [(0, _c("#ffd2e6")), (0.6, _c("#ff7fb0")), (1, _c("#cc3d77"))]))
        p.drawRoundedRect(QRectF(-s * 0.24, -s * 0.24, s * 0.48, s * 0.46), s * 0.18, s * 0.18)
        p.restore()

    def _heart(self, p, x, y, s, alpha):
        path = QPainterPath(QPointF(x, y + s * 0.35))
        path.cubicTo(x - s * 1.1, y - s * 0.3, x - s * 0.45, y - s * 1.0, x, y - s * 0.4)
        path.cubicTo(x + s * 0.45, y - s * 1.0, x + s * 1.1, y - s * 0.3, x, y + s * 0.35)
        p.setPen(Qt.NoPen)
        p.setBrush(_radial(QPointF(x - s * 0.3, y - s * 0.5), s * 1.2,
                           [(0, _c("#ffb3cf", alpha)), (1, _c("#e8306f", alpha))]))
        p.drawPath(path)

    def _extras(self, p, cx, cy, bw, bh, pose):
        t, name = pose.t, pose.name
        if name == "sleep":
            f = QFont("Helvetica", 11, QFont.Bold)
            for i in range(3):
                ph = (t * 0.45 + i / 3) % 1.0
                f.setPointSizeF(8 + ph * 8)
                p.setFont(f)
                p.setPen(_c("#4a6fb5", int(255 * (1 - ph))))
                p.drawText(QPointF(cx + bw * 0.9 + ph * 20, cy - bh * 0.4 - ph * 40), "z")
        elif name == "happy":
            for i in range(2):
                ph = (t * 0.8 + i / 2) % 1.0
                self._heart(p, cx + (i * 2 - 1) * bw * 0.6 + math.sin(ph * 6) * 4,
                            cy - bh * 0.9 - ph * 30, 7, int(255 * (1 - ph)))
        elif name == "scared":
            p.setPen(Qt.NoPen)
            p.setBrush(_radial(QPointF(cx - bw * 0.85, cy - bh * 0.4), 6,
                               [(0, _c("#e8f6ff")), (1, _c("#6cb8ea"))]))
            drop = QPainterPath(QPointF(cx - bw * 0.85, cy - bh * 0.62))
            drop.quadTo(cx - bw * 0.85 - 6, cy - bh * 0.35, cx - bw * 0.85, cy - bh * 0.32)
            drop.quadTo(cx - bw * 0.85 + 6, cy - bh * 0.35, cx - bw * 0.85, cy - bh * 0.62)
            p.drawPath(drop)
