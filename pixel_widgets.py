from math import ceil, cos, floor, pi, sin
from pathlib import Path
from time import monotonic, time

from PyQt5.QtCore import QPoint, QRect, QSettings, QTimer, Qt
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class PixelHeart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(205, 164)
        self.setAccessibleName("Pixel kalp maskotu")
        self.sprite = QPixmap(str(Path(__file__).parent / "public" / "pixel-heart-sprites.png"))
        self.started = monotonic()
        self.celebrated_at = None
        self.motion = True
        self.clock = QTimer(self, interval=80)
        self.clock.timeout.connect(self.update)
        self.clock.start()

    def set_motion(self, enabled):
        self.motion = enabled
        if enabled:
            self.started = monotonic()
            self.clock.start()
        else:
            self.clock.stop()
        self.update()

    def celebrate(self):
        self.celebrated_at = monotonic()
        if self.motion:
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        bounds = self.rect()
        width, height = bounds.width(), bounds.height()
        center = bounds.center()
        sky = QLinearGradient(0, 0, width, height)
        sky.setColorAt(0, QColor("#301b35"))
        sky.setColorAt(0.54, QColor("#653153"))
        sky.setColorAt(1, QColor("#311a38"))
        painter.fillRect(bounds, sky)
        painter.setPen(QColor("#9e6090"))
        painter.drawRect(bounds.adjusted(5, 5, -6, -6))
        painter.setPen(QColor("#58304f"))
        for y in range(12, height - 10, 4):
            painter.drawLine(10, y, width - 11, y)
        painter.setPen(QPen(QColor("#a25b8b"), 1))
        painter.drawEllipse(center.x() - width // 3, center.y() + 13, width * 2 // 3, height // 3)
        painter.drawEllipse(center.x() - width // 4, center.y() + 19, width // 2, height // 5)

        elapsed = monotonic() - self.started if self.motion else 0
        celebration = monotonic() - self.celebrated_at if self.celebrated_at is not None else 99
        cheering = self.motion and celebration < 1.7
        for index, (x, y) in enumerate(((.2, .27), (.77, .22), (.85, .57), (.29, .7), (.61, .14))):
            size = 3 + floor((elapsed * 3 + index) % 3)
            star_x, star_y = int(x * width), int(y * height)
            color = QColor("#fbd0eb" if index % 2 == 0 else "#ec8dc5")
            painter.fillRect(star_x - size, star_y - 1, 2 * size + 1, 3, color)
            painter.fillRect(star_x - 1, star_y - size, 3, 2 * size + 1, color)

        frame = 2 if cheering else int(2.6 <= elapsed % 5 <= 2.8)
        bobbing = floor((1 - cos(elapsed * 2 * pi / 3.4)) * 3)
        jump = max(0, floor(13 * sin(celebration * pi / .85))) if cheering else 0
        scale = min(width / 110, height / 83)
        sprite_width, sprite_height = int(80 * scale), int(70 * scale)
        painter.drawPixmap(
            QRect(center.x() - sprite_width // 2, center.y() - sprite_height // 2 - bobbing - jump,
                  sprite_width, sprite_height), self.sprite, QRect(frame * 80, 0, 80, 70),
        )
        if cheering and celebration < 1:
            colors = (QColor("#feda97"), QColor("#ff7cba"), QColor("#ffdfef"))
            for index in range(12):
                angle = index * pi / 6
                radius = 25 + (width // 4 + index % 2 * 10) * celebration
                point = QPoint(center.x() + int(radius * cos(angle)), center.y() + int(radius * sin(angle)))
                painter.fillRect(QRect(point, QPoint(point.x() + 4, point.y() + 4)), colors[index % 3])


class FocusClock(QFrame):
    duration = 25 * 60

    def __init__(self, settings: QSettings):
        super().__init__()
        self.setObjectName("card")
        self.settings = settings
        self.remaining = settings.value("focusRemaining", self.duration, type=float)
        self.deadline = settings.value("focusDeadline", 0, type=float)
        self.label = QLabel()
        self.label.setObjectName("clockDisplay")
        self.label.setAccessibleName("Kalan odak süresi")
        self.toggle = QPushButton()
        self.toggle.clicked.connect(self.toggle_clock)
        self.reset = QPushButton("Sıfırla")
        self.reset.setObjectName("quiet")
        self.reset.clicked.connect(self.reset_clock)
        actions = QHBoxLayout()
        actions.addWidget(self.toggle, 1)
        actions.addWidget(self.reset)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 14, 15, 14)
        heading = QLabel("ODAK SAYACI")
        heading.setObjectName("eyebrow")
        layout.addWidget(heading)
        layout.addWidget(self.label)
        layout.addLayout(actions)
        self.clock = QTimer(self, interval=250)
        self.clock.timeout.connect(self.render)
        self.render()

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
            return
        seconds = ceil(left)
        self.label.setText(f"{seconds // 60:02}:{seconds % 60:02}")
        self.toggle.setText("Duraklat" if self.deadline else "Sürdür" if 0 < left < self.duration else "Başlat")
        self.reset.setEnabled(bool(self.deadline) or left != self.duration)
        if self.deadline and not self.clock.isActive():
            self.clock.start()
        elif not self.deadline:
            self.clock.stop()
