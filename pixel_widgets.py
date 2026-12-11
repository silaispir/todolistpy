import random
from math import ceil, cos, floor, pi, sin
from pathlib import Path
from time import monotonic, time

from PyQt5.QtCore import QEasingCurve, QPointF, QRect, QRectF, QSettings, QTimer, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from motion import MOTION, Tweener

HEART = (
    ".XX.XX.",
    "XXXXXXX",
    "XXXXXXX",
    ".XXXXX.",
    "..XXX..",
    "...X...",
)
HEART_CELLS = [(x, y) for y, row in enumerate(HEART) for x, cell in enumerate(row) if cell == "X"]
HEART_INNER = [
    (x, y) for x, y in HEART_CELLS
    if all((x + dx, y + dy) in HEART_CELLS for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
]
SPARKLE_COLORS = ("#ff7cba", "#ffc75f", "#b892ff", "#7fd8be", "#ffffff")
CHEERS = ("Harika!", "Süpersin ♡", "Bir tane daha!", "Yaşasın!", "Muhteşem!", "Böyle devam!")
POKES = ("Hey! ♡", "Sen yaparsın!", "Su içtin mi?", "Bugün de güzelsin", "Hihi ♡", "Hadi bir görev?")


def draw_pixel_heart(painter, center, pixel, color, outline=None, fill_level=1.0, inner_color=None):
    """Draw a 7x6 pixel heart centred on `center`. fill_level fills the inner part from the bottom up."""
    left = center.x() - 3.5 * pixel
    top = center.y() - 3 * pixel
    painter.setPen(Qt.NoPen)
    if outline is None:
        for x, y in HEART_CELLS:
            painter.fillRect(QRectF(left + x * pixel, top + y * pixel, pixel + .5, pixel + .5), QColor(color))
        return
    for x, y in HEART_CELLS:
        painter.fillRect(QRectF(left + x * pixel, top + y * pixel, pixel + .5, pixel + .5), QColor(outline))
    fill_from = 6 - 6 * fill_level
    for x, y in HEART_INNER:
        filled = y + 1 > fill_from
        shade = QColor(color) if filled else QColor(inner_color or "#fffafd")
        painter.fillRect(QRectF(left + x * pixel, top + y * pixel, pixel + .5, pixel + .5), shade)
    if fill_level > .55:
        painter.fillRect(QRectF(left + 1 * pixel, top + 1 * pixel, pixel, pixel), QColor(255, 255, 255, 210))


def mix(first, second, amount):
    first, second = QColor(first), QColor(second)
    return QColor(
        round(first.red() + (second.red() - first.red()) * amount),
        round(first.green() + (second.green() - first.green()) * amount),
        round(first.blue() + (second.blue() - first.blue()) * amount),
    )


class MotionClock(QTimer):
    """A frame timer that only ticks while animation is switched on."""

    def __init__(self, owner, interval, active=True):
        super().__init__(owner)
        self.setInterval(interval)
        self.wanted = active
        MOTION.changed.connect(self._sync)
        self._sync()

    def want(self, active):
        self.wanted = active
        self._sync()

    def _sync(self, *_args):
        if self.wanted and MOTION.enabled:
            self.start()
        else:
            self.stop()


class PixelHeart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(215, 168)
        self.setAccessibleName("Pixel kalp maskotu")
        self.setToolTip("Bana tıkla ♡")
        self.setCursor(Qt.PointingHandCursor)
        self.sprite = QPixmap(str(Path(__file__).parent / "public" / "pixel-heart-sprites.png"))
        self.started = monotonic()
        self.celebrated_at = None
        self.bubble = ""
        self.bubble_until = 0
        self.progress = 0.0
        self.floaters = []
        self.clock = MotionClock(self, 40)
        self.clock.timeout.connect(self.tick)
        self.bubble_timer = QTimer(self, singleShot=True)
        self.bubble_timer.timeout.connect(self.update)

    # Kept for compatibility with the old API.
    def set_motion(self, enabled):
        MOTION.set_enabled(enabled)
        self.started = monotonic()
        self.update()

    @property
    def motion(self):
        return MOTION.enabled

    def set_progress(self, fraction):
        self.progress = fraction

    def say(self, text, seconds=2.2):
        self.bubble = text
        self.bubble_until = monotonic() + seconds
        self.bubble_timer.start(int(seconds * 1000) + 30)
        self.update()

    def celebrate(self, message=None):
        self.celebrated_at = monotonic()
        self.say(message or random.choice(CHEERS))
        if MOTION.enabled:
            for _ in range(7):
                self.floaters.append({
                    "x": random.uniform(.3, .7), "y": .62, "speed": random.uniform(.25, .45),
                    "drift": random.uniform(-.12, .12), "born": monotonic(),
                    "color": random.choice(("#ff7cba", "#ff9fcf", "#ffd1e8", "#ffffff")),
                    "size": random.choice((2, 2, 3)),
                })

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.celebrated_at = monotonic()
            self.say(random.choice(POKES), 1.8)
        super().mousePressEvent(event)

    def tick(self):
        now = monotonic()
        self.floaters = [heart for heart in self.floaters if now - heart["born"] < 2.4]
        if random.random() < .012:
            self.floaters.append({
                "x": random.uniform(.15, .85), "y": 1.02, "speed": random.uniform(.08, .15),
                "drift": random.uniform(-.05, .05), "born": now, "color": "#ffffff", "size": 2,
            })
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        bounds = self.rect()
        width, height = bounds.width(), bounds.height()
        center = bounds.center()
        now = monotonic()
        elapsed = now - self.started if MOTION.enabled else 0

        frame_path = QPainterPath()
        frame_path.addRoundedRect(QRectF(bounds).adjusted(2, 2, -2, -2), 18, 18)
        painter.setClipPath(frame_path)
        sky = QLinearGradient(0, 0, 0, height)
        sky.setColorAt(0, QColor("#ffe1f1"))
        sky.setColorAt(.55, QColor("#f6c9ec"))
        sky.setColorAt(1, QColor("#dcc6ff"))
        painter.fillRect(bounds, sky)

        painter.setRenderHint(QPainter.Antialiasing, False)
        for index, (cloud_x, cloud_y, speed) in enumerate(((.1, .2, 7), (.62, .12, 4), (.35, .78, 5))):
            x = (cloud_x * width + elapsed * speed) % (width + 70) - 50
            y = cloud_y * height
            painter.fillRect(QRectF(x, y, 42, 8), QColor(255, 255, 255, 190))
            painter.fillRect(QRectF(x + 8, y - 6, 22, 6), QColor(255, 255, 255, 190))
            painter.fillRect(QRectF(x + 26, y - 3, 10, 3), QColor(255, 255, 255, 190))

        for index, (x, y) in enumerate(((.12, .42), (.86, .3), (.9, .72), (.2, .66), (.72, .16), (.44, .08))):
            phase = (elapsed * 1.6 + index * .9) % 3
            size = 2 + floor(phase)
            star_x, star_y = x * width, y * height
            color = QColor("#ffffff" if index % 2 else "#ff8cc6")
            painter.fillRect(QRectF(star_x - size, star_y - 1, 2 * size + 1, 3), color)
            painter.fillRect(QRectF(star_x - 1, star_y - size, 3, 2 * size + 1), color)

        celebration = now - self.celebrated_at if self.celebrated_at is not None else 99
        cheering = celebration < 1.7
        bobbing = (1 - cos(elapsed * 2 * pi / 3.2)) * 3.5
        jump = max(0.0, 16 * sin(celebration * pi / .7)) if MOTION.enabled and celebration < .7 else 0
        squash = 0.0
        if MOTION.enabled and .7 <= celebration < 1.0:
            squash = sin((celebration - .7) / .3 * pi) * .14
        happy = cheering or (self.progress >= 1 and elapsed % 6 < 3)
        blink = 2.6 <= elapsed % 4.4 <= 2.78
        frame = 2 if happy else int(blink)

        scale = min(width / 118, height / 92)
        sprite_width, sprite_height = 80 * scale * (1 + squash), 70 * scale * (1 - squash)
        ground = center.y() + 35 * scale

        shadow_width = (52 - jump * 1.2) * scale
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(156, 92, 160, 60))
        painter.drawEllipse(QPointF(center.x(), ground), shadow_width / 2, 5 * scale)
        painter.setRenderHint(QPainter.Antialiasing, False)

        target = QRectF(center.x() - sprite_width / 2, ground - sprite_height - bobbing - jump + 6 * scale,
                        sprite_width, sprite_height)
        painter.drawPixmap(target, self.sprite, QRectF(frame * 80, 0, 80, 70))

        if cheering and MOTION.enabled and celebration < 1:
            for index in range(14):
                angle = index * pi / 7 + celebration
                radius = 28 + (width / 3.5 + index % 2 * 12) * celebration
                point = QPointF(center.x() + radius * cos(angle), center.y() - 4 + radius * sin(angle) * .8)
                size = 4 if index % 3 else 5
                painter.fillRect(QRectF(point.x(), point.y(), size, size), QColor(SPARKLE_COLORS[index % 5]))

        for heart in self.floaters:
            age = now - heart["born"]
            x = heart["x"] * width + sin(age * 3 + heart["drift"] * 40) * 6 + heart["drift"] * age * width
            y = (heart["y"] - age * heart["speed"]) * height
            color = QColor(heart["color"])
            color.setAlpha(max(0, int(255 * (1 - age / 2.4))))
            draw_pixel_heart(painter, QPointF(x, y), heart["size"], color)

        if self.bubble and now < self.bubble_until:
            self.draw_bubble(painter, now)

        painter.setClipping(False)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor("#e4a3cc"), 2))
        painter.drawRoundedRect(QRectF(bounds).adjusted(2, 2, -2, -2), 18, 18)

    def draw_bubble(self, painter, now):
        font = QFont("Lucida Console", 9)
        font.setBold(True)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(self.bubble)
        rise = 0
        if MOTION.enabled and self.celebrated_at is not None:
            age = now - self.celebrated_at
            rise = max(0.0, (1 - age / .25)) * 6
        box = QRectF(12, 10 + rise, text_width + 18, 24)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#b9508a"), 2))
        painter.setBrush(QColor("#fffafd"))
        painter.drawRoundedRect(box, 10, 10)
        tail = QPainterPath()
        tail.moveTo(box.left() + 22, box.bottom() - 1)
        tail.lineTo(box.left() + 30, box.bottom() + 8)
        tail.lineTo(box.left() + 34, box.bottom() - 1)
        painter.setPen(Qt.NoPen)
        painter.drawPath(tail)
        painter.setPen(QPen(QColor("#b9508a"), 2))
        painter.drawLine(QPointF(box.left() + 22, box.bottom()), QPointF(box.left() + 30, box.bottom() + 8))
        painter.drawLine(QPointF(box.left() + 30, box.bottom() + 8), QPointF(box.left() + 34, box.bottom()))
        painter.setPen(QColor("#7a2c5a"))
        painter.drawText(box, Qt.AlignCenter, self.bubble)


class HeartProgress(QWidget):
    """Candy-striped progress track with a little heart riding at the end."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(30)
        self.setAccessibleName("Tamamlanma yüzdesi")
        self.target = 0
        self.shown = 0.0
        self.offset = 0.0
        self.tweens = Tweener(self)
        self.clock = MotionClock(self, 60)
        self.clock.timeout.connect(self.tick)

    def value(self):
        return self.target

    def setValue(self, value):
        value = max(0, min(100, int(value)))
        if value == self.target:
            return
        self.target = value
        self.setAccessibleDescription(f"%{value}")
        self.tweens.run("value", self.shown, value, 700, self._show, easing=QEasingCurve.OutBack)

    def _show(self, value):
        self.shown = value
        self.update()

    def tick(self):
        self.offset = (self.offset + .6) % 12
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        track = QRectF(self.rect()).adjusted(1, 7, -12, -5)
        radius = track.height() / 2
        painter.setPen(QPen(QColor("#e7a8cb"), 1.5))
        painter.setBrush(QColor("#fde7f3"))
        painter.drawRoundedRect(track, radius, radius)

        amount = max(0.0, min(1.04, self.shown / 100))
        fill = QRectF(track.left(), track.top(), max(track.height(), track.width() * amount), track.height())
        if self.shown > .5:
            path = QPainterPath()
            path.addRoundedRect(fill, radius, radius)
            painter.save()
            painter.setClipPath(path)
            gradient = QLinearGradient(fill.topLeft(), fill.bottomLeft())
            gradient.setColorAt(0, QColor("#ffa6d1"))
            gradient.setColorAt(1, QColor("#f06aac"))
            painter.fillRect(fill, gradient)
            painter.setPen(QPen(QColor(255, 255, 255, 80), 4))
            x = fill.left() - 20 + self.offset
            while x < fill.right() + 20:
                painter.drawLine(QPointF(x, fill.bottom() + 2), QPointF(x + 10, fill.top() - 2))
                x += 12
            painter.fillRect(QRectF(fill.left() + 6, fill.top() + 3, max(0.0, fill.width() - 12), 2),
                             QColor(255, 255, 255, 110))
            painter.restore()
        painter.setRenderHint(QPainter.Antialiasing, False)
        heart_x = track.left() + track.width() * min(1.0, amount)
        beat = 1 + (sin(monotonic() * 6) * .08 if MOTION.enabled else 0)
        draw_pixel_heart(painter, QPointF(min(heart_x, track.right()), track.center().y()), 2.6 * beat,
                         "#ff5fa8", outline="#8d2f63", fill_level=1)


class FocusRing(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(86, 86)
        self.fraction = 1.0
        self.text = "25:00"
        self.running = False

    def show_state(self, fraction, text, running):
        self.fraction, self.text, self.running = fraction, text, running
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 10
        ring = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        painter.setPen(QPen(QColor("#fbe0ef"), 7, Qt.SolidLine, Qt.RoundCap))
        painter.drawEllipse(ring)
        span = -int(360 * 16 * self.fraction)
        painter.setPen(QPen(QColor("#f27ab7"), 7, Qt.SolidLine, Qt.RoundCap))
        if self.fraction > 0:
            painter.drawArc(ring, 90 * 16, span)
        angle = pi / 2 - 2 * pi * self.fraction
        end = QPointF(ring.center().x() + side / 2 * cos(angle), ring.center().y() - side / 2 * sin(angle))
        beat = 1 + (sin(monotonic() * 7) * .15 if self.running and MOTION.enabled else 0)
        painter.setRenderHint(QPainter.Antialiasing, False)
        draw_pixel_heart(painter, end, 2 * beat, "#ff5fa8", outline="#8d2f63")
        painter.setRenderHint(QPainter.Antialiasing)
        font = QFont("Lucida Console", 12)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#8a3265"))
        painter.drawText(ring, Qt.AlignCenter, self.text)
        if self.running and side > 110:
            small = QFont("Segoe UI", 8)
            painter.setFont(small)
            painter.setPen(QColor("#b07399"))
            painter.drawText(ring.adjusted(0, side * .42, 0, 0), Qt.AlignHCenter | Qt.AlignTop, "odaklan ♡")


class FocusClock(QFrame):
    duration = 25 * 60
    finished = pyqtSignal()

    def __init__(self, settings: QSettings):
        super().__init__()
        self.setObjectName("card")
        self.settings = settings
        self.remaining = settings.value("focusRemaining", self.duration, type=float)
        self.deadline = settings.value("focusDeadline", 0, type=float)
        self.ring = FocusRing()
        self.ring.setAccessibleName("Kalan odak süresi")
        self.toggle = QPushButton()
        self.toggle.setCursor(Qt.PointingHandCursor)
        self.toggle.clicked.connect(self.toggle_clock)
        self.reset = QPushButton("Sıfırla")
        self.reset.setObjectName("quiet")
        self.reset.setCursor(Qt.PointingHandCursor)
        self.reset.clicked.connect(self.reset_clock)
        actions = QVBoxLayout()
        actions.setSpacing(6)
        actions.addStretch()
        actions.addWidget(self.toggle)
        actions.addWidget(self.reset)
        actions.addStretch()
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.ring, 1)
        row.addLayout(actions)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 12, 13, 12)
        heading = QLabel("ODAK SAYACI")
        heading.setObjectName("eyebrow")
        layout.addWidget(heading)
        layout.addLayout(row)
        self.clock = QTimer(self, interval=100)
        self.clock.timeout.connect(self.render)
        self.render()

    @property
    def label(self):
        return self.ring

    def update_state(self, remaining, deadline=0):
        self.remaining, self.deadline = remaining, deadline
        self.settings.setValue("focusRemaining", remaining)
        self.settings.setValue("focusDeadline", deadline)
        self.render()

    def seconds_left(self):
        return max(0, self.deadline - time()) if self.deadline else self.remaining

    def toggle_clock(self):
        left = self.seconds_left()
        if self.deadline:
            self.update_state(left)
        else:
            left = left or self.duration
            self.update_state(left, time() + left)

    def reset_clock(self):
        self.update_state(self.duration)

    def render(self):
        left = self.seconds_left()
        if self.deadline and not left:
            self.update_state(0)
            self.finished.emit()
            return
        seconds = ceil(left)
        text = f"{seconds // 60:02}:{seconds % 60:02}"
        self.ring.setAccessibleDescription(text)
        self.ring.show_state(left / self.duration, text, bool(self.deadline))
        self.toggle.setText("Duraklat" if self.deadline else "Sürdür" if 0 < left < self.duration else "Başlat")
        self.reset.setEnabled(bool(self.deadline) or left != self.duration)
        if self.deadline and not self.clock.isActive():
            self.clock.start()
        elif not self.deadline:
            self.clock.stop()


class WavyTitle(QWidget):
    """Pixel title whose letters do a little wave every few seconds."""

    def __init__(self, text):
        super().__init__()
        self.text = text
        self.setAccessibleName(text)
        self.font = QFont("Lucida Console", 26)
        self.font.setBold(True)
        self.setMinimumHeight(46)
        self.started = monotonic()
        self.clock = MotionClock(self, 40)
        self.clock.timeout.connect(self.update)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setFont(self.font)
        metrics = painter.fontMetrics()
        elapsed = (monotonic() - self.started) % 5 if MOTION.enabled else 99
        x = 0.0
        baseline = metrics.ascent() + 8
        for index, letter in enumerate(self.text):
            wave_at = elapsed * 9 - index
            lift = sin(wave_at / 3 * pi) * 5 if 0 < wave_at < 3 else 0
            painter.setPen(QColor("#f7b6d6"))
            painter.drawText(QPointF(x + 3, baseline - lift + 3), letter)
            painter.setPen(QColor("#9a2a61"))
            painter.drawText(QPointF(x, baseline - lift), letter)
            x += metrics.horizontalAdvance(letter)
        self.setMinimumWidth(int(x) + 6)


class Backdrop:
    """Soft drifting pixel hearts painted behind the whole board."""

    def __init__(self, widget, count=16):
        self.widget = widget
        self.particles = [self._spawn(random.random()) for _ in range(count)]
        self.last = monotonic()
        self.clock = MotionClock(widget, 50)
        self.clock.timeout.connect(self.tick)

    @staticmethod
    def _spawn(y=1.05):
        return {
            "x": random.random(), "y": y, "speed": random.uniform(.012, .03),
            "sway": random.uniform(0, 2 * pi), "size": random.choice((2, 2, 3, 4)),
            "kind": random.choice(("heart", "heart", "spark")),
            "color": random.choice(("#f9bfdc", "#f3c8ff", "#ffd6e8", "#ffe0b8")),
        }

    def _rect(self, particle):
        width, height = self.widget.width(), self.widget.height()
        x = particle["x"] * width + sin(particle["sway"]) * 14
        y = particle["y"] * height
        reach = particle["size"] * 5
        return QRect(int(x - reach), int(y - reach), reach * 2, reach * 2)

    def tick(self):
        now = monotonic()
        step = min(.2, now - self.last)
        self.last = now
        for index, particle in enumerate(self.particles):
            before = self._rect(particle)
            particle["y"] -= particle["speed"] * step
            particle["sway"] += step * 1.2
            if particle["y"] < -.05:
                particle = self.particles[index] = self._spawn()
            self.widget.update(before.united(self._rect(particle)))

    def paint(self, painter):
        width, height = self.widget.width(), self.widget.height()
        gradient = QLinearGradient(0, 0, width, height)
        gradient.setColorAt(0, QColor("#fff6fa"))
        gradient.setColorAt(.6, QColor("#ffeef6"))
        gradient.setColorAt(1, QColor("#f6ecff"))
        painter.fillRect(self.widget.rect(), gradient)
        painter.setPen(Qt.NoPen)
        dot = QColor("#fbdcea")
        for y in range(10, height, 26):
            for x in range(10 + (y // 26 % 2) * 13, width, 26):
                painter.fillRect(QRectF(x, y, 2, 2), dot)
        for particle in self.particles:
            center = QPointF(particle["x"] * width + sin(particle["sway"]) * 14, particle["y"] * height)
            if particle["kind"] == "heart":
                draw_pixel_heart(painter, center, particle["size"], particle["color"])
            else:
                size = particle["size"] + 1
                color = QColor(particle["color"])
                painter.fillRect(QRectF(center.x() - size, center.y() - 1, 2 * size + 1, 3), color)
                painter.fillRect(QRectF(center.x() - 1, center.y() - size, 3, 2 * size + 1), color)
