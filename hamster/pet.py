"""The desktop hamster window: walking, sitting, sleeping, eating and
reacting to the mouse cursor, in the spirit of the old chomikuj.pl hamster."""
import math
import os
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QMenu, QWidget

from .renderer import HamsterRenderer, Pose

try:
    import Quartz
except ImportError:  # not on macOS / pyobjc missing: walk only on the screen bottom
    Quartz = None

GRAVITY = 1900.0
WALK_SPEED = 65.0
RUN_SPEED = WALK_SPEED * 1.9   # running: a bit faster than walking
SPEECH_ENABLED = False   # speech bubbles are switched off for now

PHRASES_RANDOM = ["Pobierz mnie!", "Chomikuj wszystko!", "Mam pełne policzki!", "Gdzie moje ziarenka?",
                  "Nudzę się...", "Zbieram pliki!", "Pi pi!", "Ale tu wysoko!", "Pogłaszcz mnie!"]
PHRASES_HOVER = ["Cześć!", "Hej hej!", "To ja, chomik!", "Pogłaszcz mnie!", "Pi pi!", "Co tam?"]
PHRASES_EAT = ["Mniam!", "Mniam mniam!", "Pyszne ziarenko!"]
PHRASES_WAKE = ["Co?! Kto tam?", "Spałem!", "Aaa! Obudziłeś mnie!"]
PHRASES_SCARED = ["Aaa!", "Uciekam!", "Spokojnie!"]
PHRASES_DROP = ["Łiii!", "Postaw mnie!", "Wysoko!", "Hej!"]


class HamsterPet(QWidget):
    W, H = 220, 200          # window size; hamster stands near the bottom
    FOOT = 10                # distance from the window's bottom to the ground line
    HEAD = 106               # from the feet to the top of the head (airborne pose)

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.NoDropShadowWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self.W, self.H)
        self.setWindowTitle("Chomik")

        self.renderer = HamsterRenderer()
        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.hx = float(geo.center().x())
        self.hy = float(geo.top() + 220)
        self.vx = self.vy = 0.0
        self.facing = random.choice((-1, 1))
        self.turn = 0.0
        self.look = [0.0, 0.0]
        self.platform = None                 # "floor", a window id, or None (in the air)
        self.windows = {}                    # id -> (x0, x1, top, order)
        self.win_rects = []                  # front-to-back list of (x0, y0, x1, y1, id)
        self.state, self.state_left, self.state_t = "fall", 0.0, 0.0
        self.idle_count = 0
        self.anim_t = 0.0
        self.blink_left, self.next_blink = 0.0, random.uniform(2, 5)
        self.bubble, self.bubble_left = None, 0.0
        self.next_chatter = random.uniform(15, 35)
        self.hovering = False
        self.edge_handled = False
        self.next_jump_check = 3.0
        self.cursor_prev, self.cursor_speed = QCursor.pos(), 0.0
        self.drag_offset, self.drag_hist, self.drag_moved = None, [], False
        self.last = time.monotonic()
        self.win_refresh = 0.0

        self._refresh_windows()
        self._place()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    # ------------------------------------------------------------ macOS bits
    def setup_native(self):
        """Keep the hamster on every Space and above full-screen apps (macOS)."""
        try:
            import objc
            view = objc.objc_object(c_void_p=int(self.winId()))
            win = view.window()
            # canJoinAllSpaces | stationary | fullScreenAuxiliary | ignoresCycle
            win.setCollectionBehavior_((1 << 0) | (1 << 4) | (1 << 8) | (1 << 6))
            win.setLevel_(3)  # floating
        except Exception:
            pass

    # ---------------------------------------------------------- environment
    def _refresh_windows(self):
        self.windows, self.win_rects = {}, []
        if Quartz is None:
            return
        try:
            info = Quartz.CGWindowListCopyWindowInfo(
                Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
                Quartz.kCGNullWindowID)
        except Exception:
            return
        me = os.getpid()
        for order, w in enumerate(info or []):
            if w.get("kCGWindowOwnerPID") == me or w.get("kCGWindowLayer", 0) != 0:
                continue
            if w.get("kCGWindowAlpha", 1) < 0.1:
                continue
            b = w.get("kCGWindowBounds") or {}
            x, y, ww, hh = b.get("X", 0), b.get("Y", 0), b.get("Width", 0), b.get("Height", 0)
            if ww < 160 or hh < 80:
                continue
            wid = w.get("kCGWindowNumber")
            self.win_rects.append((x, y, x + ww, y + hh, wid))
            self.windows[wid] = (x, x + ww, y, len(self.win_rects) - 1)

    def _screen_geo(self):
        scr = QGuiApplication.screenAt(QPointF(self.hx, self.hy - 30).toPoint()) or QGuiApplication.primaryScreen()
        return scr.availableGeometry()

    def _floor_y(self):
        g = self._screen_geo()
        return float(g.bottom())

    def _top_usable(self, wid, x):
        """y of window `wid`'s top edge at x if the hamster could stand there, else None."""
        w = self.windows.get(wid)
        if not w:
            return None
        x0, x1, top, order = w
        if not (x0 + 12 <= x <= x1 - 12):
            return None
        g = self._screen_geo()
        if top < g.top() + 90:     # no room above (e.g. maximised window)
            return None
        for fx0, fy0, fx1, fy1, _ in self.win_rects[:order]:   # windows in front of it
            if fx0 <= x <= fx1 and fy0 - 2 <= top - 6 <= fy1:
                return None
        return top

    # ----------------------------------------------------------------- states
    def set_state(self, name, duration=None):
        self.state = name
        self.state_t = 0.0
        self.state_left = duration if duration is not None else {
            "walk": random.uniform(3, 9), "idle": random.uniform(2, 5), "eat": random.uniform(4, 6),
            "sleep": random.uniform(15, 35), "wave": 2.6, "happy": 2.0, "scared": 1.0, "land": 0.25,
            "run": random.uniform(2.0, 4.0), "bath": random.uniform(9, 15),
        }.get(name, 1.0)
        if name == "walk":
            self.edge_handled = False
        if name == "run":   # run in the direction with more room
            g = self._screen_geo()
            lo, hi = g.left(), g.right()
            w = self.windows.get(self.platform)
            if w:
                lo, hi = max(lo, w[0]), min(hi, w[1])
            room = (self.hx - lo) if self.facing < 0 else (hi - self.hx)
            if room < 180:
                self.facing *= -1
        if name == "eat" and random.random() < 0.6:
            self.say(random.choice(PHRASES_EAT))

    def next_state(self):
        if self.state == "idle":
            self.idle_count += 1
        if self.idle_count >= 3 and random.random() < 0.5:
            self.idle_count = 0
            self.set_state("sleep")
            return
        # "bath" is never picked here: it only starts from the right-click menu
        choice = random.choices(["walk", "idle", "eat", "sleep", "run"],
                                [44, 24, 12, 6, 9])[0]
        if choice == "walk":
            if random.random() < 0.4:
                self.facing *= -1
        if choice == "sleep":
            self.idle_count = 0
        self.set_state(choice)

    def say(self, text, seconds=2.6):
        if not SPEECH_ENABLED:
            return
        self.bubble, self.bubble_left = text, seconds

    def jump_to(self, tx, ty):
        h = max(0.0, self.hy - ty)
        vy0 = -math.sqrt(2 * GRAVITY * (h + 45))
        disc = vy0 * vy0 + 2 * GRAVITY * (ty - self.hy)
        tt = (-vy0 + math.sqrt(max(disc, 0))) / GRAVITY
        self.vx, self.vy = (tx - self.hx) / max(tt, 0.1), vy0
        self.facing = 1 if tx >= self.hx else -1
        self.platform = None
        self.set_state("jump", 99)

    def hop(self, vx, vy):
        self.vx, self.vy = vx, vy
        self.platform = None
        self.set_state("jump", 99)

    # ------------------------------------------------------------------- tick
    def _tick(self):
        now = time.monotonic()
        dt = min(now - self.last, 0.1)
        self.last = now
        self.anim_t += dt
        self.state_t += dt

        self.win_refresh -= dt
        if self.win_refresh <= 0:
            self._refresh_windows()
            self.win_refresh = 0.35

        self._cursor(dt)
        self._behaviour(dt)
        self._physics(dt)

        # blinking
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink_left, self.next_blink = 0.14, random.uniform(2, 6)
        self.blink_left = max(0.0, self.blink_left - dt)
        # speech bubble / random chatter
        self.bubble_left -= dt
        if self.bubble_left <= 0:
            self.bubble = None
        self.next_chatter -= dt
        if self.next_chatter <= 0:
            self.next_chatter = random.uniform(20, 45)
            if self.state in ("walk", "idle"):
                self.say(random.choice(PHRASES_RANDOM))

        self._place()
        self.update()

    def _cursor(self, dt):
        c = QCursor.pos()
        dx, dy = c.x() - self.cursor_prev.x(), c.y() - self.cursor_prev.y()
        self.cursor_prev = c
        self.cursor_speed = self.cursor_speed * 0.6 + (math.hypot(dx, dy) / max(dt, 1e-3)) * 0.4

        headx, heady = self.hx, self.hy - 42
        vx, vy = c.x() - headx, c.y() - heady
        d = math.hypot(vx, vy)

        # eyes follow the cursor when it's around
        if d < 600 and self.state != "sleep":
            k = min(1.0, d / 90)
            tl = [vx / max(d, 1) * k, vy / max(d, 1) * k]
        else:
            tl = [math.sin(self.anim_t * 0.7) * 0.5, math.sin(self.anim_t * 0.4) * 0.2]
        self.look[0] += (tl[0] - self.look[0]) * min(1, dt * 10)
        self.look[1] += (tl[1] - self.look[1]) * min(1, dt * 10)

        # head turning: towards walk direction, else towards a nearby cursor
        if self.state in ("walk", "run"):
            target_turn = self.facing * 1.0
        elif self.state in ("jump", "fall"):
            target_turn = self.facing * 0.6
        elif d < 400 and self.state != "sleep":
            target_turn = max(-1.0, min(1.0, vx / 200))
        else:
            target_turn = 0.0
        self.turn += (target_turn - self.turn) * min(1, dt * 6)

        if self.state in ("drag", "fall", "jump"):
            self.hovering = d < 45
            return

        hover = d < 45
        if self.state == "bath":     # busy singing in the tub: no reactions
            self.hovering = hover
            return
        if hover and not self.hovering:
            if self.state == "sleep":
                self.say(random.choice(PHRASES_WAKE))
                self.hop(0, -420)
                self.state = "scared"
            else:
                if random.random() < 0.5:
                    self.set_state("wave")
                else:
                    self.set_state("happy")
                self.say(random.choice(PHRASES_HOVER))
        elif hover and self.state in ("wave", "happy"):
            self.state_left = max(self.state_left, 0.6)   # keep reacting while hovered
        self.hovering = hover

        # a fast-moving cursor close by startles the hamster
        if not hover and self.cursor_speed > 2600 and d < 140 and self.state not in ("sleep", "scared"):
            away = -1 if vx > 0 else 1
            self.facing = away
            self.say(random.choice(PHRASES_SCARED), 1.5)
            self.hop(away * 260, -520)
            self.state = "scared"

    def _behaviour(self, dt):
        if self.state in ("drag", "fall", "jump") or (self.state == "scared" and self.platform is None):
            return
        if self.state == "walk":
            self._walk(dt)
        elif self.state == "run":
            self._run(dt)
        self.state_left -= dt
        if self.state_left <= 0:
            if self.state in ("land", "scared", "wave", "happy"):
                self.set_state("idle", random.uniform(0.8, 2.0))
            else:
                self.next_state()

    def _run(self, dt):
        """Short sprint in one direction; stops at the edge of the screen or window."""
        g = self._screen_geo()
        nx = self.hx + self.facing * RUN_SPEED * dt
        edge = nx < g.left() + 45 or nx > g.right() - 45
        w = self.windows.get(self.platform)
        if w and ((self.facing < 0 and nx < w[0] + 22) or (self.facing > 0 and nx > w[1] - 22)):
            edge = True
        if edge:
            self.set_state("idle", random.uniform(1.0, 2.0))
            return
        self.hx = nx

    def _walk(self, dt):
        g = self._screen_geo()
        nx = self.hx + self.facing * WALK_SPEED * dt
        # screen edges: turn around
        if nx < g.left() + 45 or nx > g.right() - 45:
            self.facing *= -1
            return
        # edges of the window we stand on: turn around or walk off
        if self.platform not in (None, "floor"):
            w = self.windows.get(self.platform)
            if w:
                x0, x1, _, _ = w
                near_edge = (self.facing < 0 and nx < x0 + 22) or (self.facing > 0 and nx > x1 - 22)
                if near_edge and not self.edge_handled:
                    self.edge_handled = True
                    if random.random() < 0.55:
                        self.facing *= -1
                        return
                if not near_edge:
                    self.edge_handled = False
        self.hx = nx

        # sometimes climb onto a window
        self.next_jump_check -= dt
        if self.next_jump_check <= 0:
            self.next_jump_check = random.uniform(2.5, 5)
            if random.random() < 0.45:
                self._try_jump_up()

    def _try_jump_up(self):
        cands = []
        for wid, (x0, x1, top, _) in self.windows.items():
            if wid == self.platform or not (30 < self.hy - top < 420):
                continue
            lo, hi = max(x0 + 40, self.hx - 320), min(x1 - 40, self.hx + 320)
            if lo >= hi:
                continue
            tx = random.uniform(lo, hi)
            if self._top_usable(wid, tx) is not None:
                cands.append((tx, top))
        if cands:
            tx, top = random.choice(cands)
            self.say(random.choice(["Hop!", "Wskakuję!", "Hop siup!"]), 1.4)
            self.jump_to(tx, top)

    def _physics(self, dt):
        if self.state == "drag":
            return
        if self.platform is not None:
            # stand on the floor or ride on a window
            if self.platform == "floor":
                self.hy = self._floor_y()
                return
            top = self._top_usable(self.platform, self.hx)
            if top is not None:
                self.hy = float(top)
                return
            self.platform = None        # window moved / closed / walked off it
            self.vx = {"walk": WALK_SPEED, "run": RUN_SPEED}.get(self.state, 0.0) * self.facing
            self.vy = 0.0
            self.set_state("fall", 99)
            if random.random() < 0.5:
                self.say(random.choice(PHRASES_DROP), 1.4)

        # airborne
        g = self._screen_geo()
        prev = self.hy
        self.vy = min(self.vy + GRAVITY * dt, 2200)
        self.hx += self.vx * dt
        self.hy += self.vy * dt
        if self.hx < g.left() + 40 or self.hx > g.right() - 40:
            self.hx = max(g.left() + 40, min(g.right() - 40, self.hx))
            self.vx = -self.vx * 0.5
        top_limit = g.top() + self.HEAD          # head touches the top of the screen
        if self.hy < top_limit and self.vy < 0:
            self.hy = top_limit + (top_limit - self.hy)        # reflect the overshoot
            self.vy = -self.vy * 0.6                           # bounce off the top
            self.vx *= 0.9
        if self.vy <= 0:
            return
        best, best_y = None, None
        floor = self._floor_y()
        if prev <= floor + 1 and self.hy >= floor:
            best, best_y = "floor", floor
        for wid in self.windows:
            top = self._top_usable(wid, self.hx)
            if top is not None and prev <= top <= self.hy and (best_y is None or top < best_y):
                best, best_y = wid, top
        if best is None and self.hy > floor:   # safety net
            best, best_y = "floor", floor
        if best is not None:
            self.platform, self.hy = best, float(best_y)
            self.vx = self.vy = 0.0
            self.set_state("land")

    def _place(self):
        # macOS won't put a window above the menu bar, so near the top the window
        # stays put and the hamster is drawn higher inside it instead.
        wy = max(self.hy - (self.H - self.FOOT), self._screen_geo().top())
        self.ground = self.hy - wy
        self.move(int(self.hx - self.W / 2), int(wy))

    # -------------------------------------------------------------- painting
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        name = {"jump": "jump", "fall": "fall"}.get(self.state, self.state)
        if self.state == "scared" and self.platform is None:
            name = "scared"
        pose = Pose(name=name, t=self.anim_t, turn=self.turn, look=tuple(self.look),
                    blink=self.blink_left > 0,
                    shadow=0.0 if self.platform is None else 1.0)
        self.renderer.draw(p, self.W / 2, self.ground, pose)
        if self.bubble:
            self._draw_bubble(p, self.bubble)
        p.end()

    def _draw_bubble(self, p, text):
        f = QFont("Helvetica", 12, QFont.Bold)
        p.setFont(f)
        fm = QFontMetrics(f)
        rect = fm.boundingRect(QRectF(0, 0, self.W - 30, 60).toRect(), Qt.TextWordWrap | Qt.AlignCenter, text)
        bw, bh = rect.width() + 20, rect.height() + 12
        x = max(4, min(self.W - bw - 4, self.W / 2 + 10 - bw / 2))
        y = 6
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, bw, bh), 10, 10)
        tail = QPainterPath(QPointF(self.W / 2 - 4, y + bh - 1))
        tail.lineTo(self.W / 2 - 12, y + bh + 14)
        tail.lineTo(self.W / 2 + 8, y + bh - 1)
        path = path.united(tail)
        p.setPen(QPen(QColor("#5b4a52"), 1.5))
        p.setBrush(QColor(255, 255, 255, 240))
        p.drawPath(path)
        p.setPen(QColor("#3a2c33"))
        p.drawText(QRectF(x, y, bw, bh), Qt.TextWordWrap | Qt.AlignCenter, text)

    # ------------------------------------------------------------------ mouse
    def _on_hamster(self, pos):
        return math.hypot(pos.x() - self.W / 2, pos.y() - (self.ground - 40)) < 55

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._on_hamster(e.position()):
            g = e.globalPosition()
            self.drag_offset = (g.x() - self.hx, g.y() - self.hy)
            self.drag_hist = [(time.monotonic(), g.x(), g.y())]
            self.drag_moved = False
        elif e.button() == Qt.RightButton:
            self._menu(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self.drag_offset is None:
            return
        g = e.globalPosition()
        if not self.drag_moved and math.hypot(g.x() - self.drag_hist[0][1], g.y() - self.drag_hist[0][2]) > 4:
            self.drag_moved = True
            self.platform = None
            self.set_state("drag", 99)
            self.say(random.choice(PHRASES_DROP), 1.6)
        if self.drag_moved:
            self.hx, self.hy = g.x() - self.drag_offset[0], g.y() - self.drag_offset[1]
            self.hy = max(self.hy, self._screen_geo().top() + self.HEAD)
            self.drag_hist = (self.drag_hist + [(time.monotonic(), g.x(), g.y())])[-6:]
            self._place()

    def mouseReleaseEvent(self, e):
        if self.drag_offset is None:
            return
        if self.drag_moved:
            (t0, x0, y0), (t1, x1, y1) = self.drag_hist[0], self.drag_hist[-1]
            span = max(t1 - t0, 1e-3)
            self.vx = max(-1500, min(1500, (x1 - x0) / span))
            self.vy = max(-1500, min(1500, (y1 - y0) / span))
            self.set_state("fall", 99)
        else:   # simple click: the hamster is happy
            self.set_state("happy")
            self.say(random.choice(["Hihi!", "Łaskocze!", "Pi pi!"]), 1.5)
        self.drag_offset = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.platform is not None:
            self.say("Hop!", 1.2)
            self.hop(0, -650)

    def _menu(self, pos):
        m = QMenu()
        m.addAction("Nakarm (feed)", lambda: self.platform and self.set_state("eat"))
        m.addAction("Śpij (sleep)", lambda: self.platform and self.set_state("sleep"))
        m.addAction("Skacz (jump)", lambda: self.platform and self.hop(0, -650))
        m.addAction("Spaceruj (walk)", lambda: self.platform and self.set_state("walk"))
        m.addAction("Biegaj (run)", lambda: self.platform and self.set_state("run"))
        m.addAction("Kąpiel (bath)", lambda: self.platform and self.set_state("bath"))
        m.addSeparator()
        m.addAction("Zakończ (quit)", QGuiApplication.quit)
        m.exec(pos)
