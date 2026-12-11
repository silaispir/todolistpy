import random
from datetime import date
from math import cos, pi, sin
from time import monotonic

from PyQt5.QtCore import QEasingCurve, QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from motion import Tweener
from pixel_widgets import SPARKLE_COLORS, draw_pixel_heart, mix
from task_store import PRIORITIES

CARD_HEIGHT = 58
CATEGORY_COLORS = {
    "Kişisel": ("#ffd3e8", "#9b2c64"),
    "Okul": ("#e4d8ff", "#5b3d9c"),
    "Proje": ("#cdf3e4", "#21705a"),
    "Diğer": ("#ffe5c7", "#8a5420"),
}


class TaskCard(QWidget):
    clicked = pyqtSignal(int)
    double_clicked = pyqtSignal(int)
    toggle_requested = pyqtSignal(int, bool)

    def __init__(self, task):
        super().__init__()
        self.task = task
        self.selected = False
        self.focused = False
        self.leaving = False
        self.appear = 1.0
        self.hover = 0.0
        self.check = 1.0 if task.completed else 0.0
        self.strike = 1.0 if task.completed else 0.0
        self.pop = 0.0
        self.burst = 1.0
        self.toggled_at = 0.0
        self.tweens = Tweener(self)
        self.setMouseTracking(True)
        self.setFixedHeight(CARD_HEIGHT)
        self.setAttribute(Qt.WA_Hover)
        self.update_accessibility()

    # ---- data -------------------------------------------------------------
    def set_task(self, task):
        changed = task.completed != self.task.completed
        self.task = task
        self.update_accessibility()
        if changed:
            self.toggled_at = monotonic()
            self.play_check(task.completed)
        self.update()

    def update_accessibility(self):
        task = self.task
        state = "tamamlandı" if task.completed else "açık"
        due = f", son tarih {task.due_date.strftime('%d.%m.%Y')}" if task.due_date else ""
        self.setAccessibleName(f"{task.title}, {task.category}, {PRIORITIES[task.priority]} öncelik{due}, {state}")

    # ---- animations ---------------------------------------------------------
    def _set(self, name):
        def apply(value):
            setattr(self, name, value)
            self.update()
        return apply

    def play_enter(self, delay=0, grow=True):
        self.leaving = False
        if grow:
            self.tweens.run("height", 0, CARD_HEIGHT, 320, lambda value: self.setFixedHeight(round(value)),
                            easing=QEasingCurve.OutCubic, delay=delay)
        else:
            self.setFixedHeight(CARD_HEIGHT)
        self.tweens.run("appear", 0, 1, 460, self._set("appear"), easing=QEasingCurve.OutBack, delay=delay)

    def play_leave(self, on_done, delay=0):
        self.leaving = True
        self.tweens.run("appear", self.appear, 0, 260, self._set("appear"), easing=QEasingCurve.InCubic, delay=delay)
        self.tweens.run("height", self.height(), 0, 300, lambda value: self.setFixedHeight(round(value)),
                        easing=QEasingCurve.InOutCubic, delay=delay + 120, on_done=on_done)

    def play_check(self, completed):
        if completed:
            self.tweens.run("check", self.check, 1, 380, self._set("check"), easing=QEasingCurve.OutCubic)
            self.tweens.run("pop", 0, 1, 520, self._set("pop"), easing=QEasingCurve.Linear)
            self.tweens.run("burst", 0, 1, 650, self._set("burst"), easing=QEasingCurve.OutCubic)
            self.tweens.run("strike", self.strike, 1, 420, self._set("strike"), easing=QEasingCurve.InOutCubic,
                            delay=120)
            self.sparks = [(random.uniform(0, 2 * pi), random.uniform(.7, 1.2), random.choice(SPARKLE_COLORS))
                           for _ in range(10)]
        else:
            self.tweens.run("check", self.check, 0, 260, self._set("check"))
            self.tweens.run("strike", self.strike, 0, 300, self._set("strike"))

    # ---- input --------------------------------------------------------------
    def heart_rect(self):
        return QRectF(10, (self.height() - 34) / 2, 34, 34)

    def enterEvent(self, event):
        self.tweens.run("hover", self.hover, 1, 180, self._set("hover"))
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.tweens.run("hover", self.hover, 0, 220, self._set("hover"))
        self.unsetCursor()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        if self.heart_rect().contains(event.pos()):
            self.setCursor(Qt.PointingHandCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton or self.leaving:
            return
        self.clicked.emit(self.task.id)
        if self.heart_rect().contains(event.pos()):
            self.toggle_requested.emit(self.task.id, not self.task.completed)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and not self.heart_rect().contains(event.pos()) and not self.leaving:
            self.double_clicked.emit(self.task.id)

    # ---- painting -----------------------------------------------------------
    def paintEvent(self, event):
        if self.appear <= 0.01:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(max(0.0, min(1.0, self.appear)))
        lift = self.hover * 2
        slide = (1 - self.appear) * 16
        painter.translate(slide, 0)
        body = QRectF(2, 2 - lift, self.width() - 6, CARD_HEIGHT - 10)
        if self.height() < CARD_HEIGHT:
            body.moveTop(2 - lift - (CARD_HEIGHT - self.height()) / 2)

        task = self.task
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(236, 160, 200, 70 + int(50 * self.hover)))
        painter.drawRoundedRect(body.translated(0, 3 + lift * 1.5), 15, 15)
        fill = "#ffe8f4" if self.selected else "#fffdfe"
        if task.completed:
            fill = mix(fill, "#fbf3f8", .6).name()
        border = "#c2558f" if self.selected else mix("#efc2dc", "#d987b4", self.hover).name()
        painter.setPen(QPen(QColor(border), 2))
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(body, 15, 15)
        if self.focused and self.selected:
            painter.setPen(QPen(QColor("#a33471"), 1, Qt.DashLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(body.adjusted(3, 3, -3, -3), 12, 12)

        heart_center = QPointF(27, body.center().y())
        scale = 1 + sin(self.pop * pi) * .45 * (1 - self.pop * .4) if self.pop < 1 else 1
        painter.setRenderHint(QPainter.Antialiasing, False)
        draw_pixel_heart(painter, heart_center, 3.2 * scale, "#ff5fa8",
                         outline=mix("#d58ab5", "#8d2f63", max(self.check, self.hover * .6)).name(),
                         fill_level=self.check, inner_color="#fff4fa")
        if self.burst < 1 and getattr(self, "sparks", None):
            for angle, reach, color in self.sparks:
                distance = 10 + 22 * self.burst * reach
                point = QPointF(heart_center.x() + cos(angle) * distance, heart_center.y() + sin(angle) * distance)
                size = 4 * (1 - self.burst) + 1
                spark = QColor(color)
                spark.setAlpha(int(255 * (1 - self.burst)))
                painter.fillRect(QRectF(point.x() - size / 2, point.y() - size / 2, size, size), spark)
        painter.setRenderHint(QPainter.Antialiasing)

        chips = self.chip_specs()
        chip_font = QFont("Segoe UI", 8)
        chip_font.setBold(True)
        chip_metrics = QFontMetrics(chip_font)
        right = body.right() - 10
        painter.setFont(chip_font)
        for text, background, foreground in reversed(chips):
            width = chip_metrics.horizontalAdvance(text) + 16
            chip = QRectF(right - width, body.center().y() - 11, width, 22)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(background))
            painter.drawRoundedRect(chip, 11, 11)
            painter.setPen(QColor(foreground))
            painter.drawText(chip, Qt.AlignCenter, text)
            right = chip.left() - 6

        title_font = QFont("Segoe UI", 10)
        title_font.setWeight(QFont.DemiBold)
        painter.setFont(title_font)
        metrics = painter.fontMetrics()
        text_left = 52
        available = max(20, right - text_left - 8)
        title = metrics.elidedText(task.title, Qt.ElideRight, int(available))
        painter.setPen(mix("#3b2240", "#a58aa0", self.check))
        text_box = QRectF(text_left, body.top(), available, body.height())
        painter.drawText(text_box, Qt.AlignVCenter | Qt.AlignLeft, title)
        if self.strike > 0:
            length = metrics.horizontalAdvance(title) * self.strike
            y = body.center().y() + 1
            painter.setPen(QPen(QColor("#e27bb1"), 2.2, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(text_left - 2, y), QPointF(text_left - 2 + length + 4, y))

    def chip_specs(self):
        task = self.task
        background, foreground = CATEGORY_COLORS.get(task.category, ("#f3e6ee", "#6a4a60"))
        chips = [(task.category, background, foreground)]
        if task.priority == "high":
            chips.append(("♥ Yüksek", "#ff8fc3", "#ffffff"))
        elif task.priority == "low":
            chips.append(("Düşük", "#eef0f5", "#6b6f86"))
        if task.due_date:
            today = date.today()
            if task.due_date == today:
                chips.append(("Bugün", "#fff1b8", "#7a5c00"))
            elif task.due_date < today and not task.completed:
                chips.append((task.due_date.strftime("%d.%m"), "#ffd1d9", "#a32358"))
            else:
                chips.append((task.due_date.strftime("%d.%m"), "#f4eaf2", "#74516c"))
        return chips


class EmptyState(QWidget):
    def __init__(self):
        super().__init__()
        self.message = "İlk görevini ekle ♡"
        self.setMinimumHeight(150)

    def set_message(self, message):
        self.message = message
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        center = QPointF(self.width() / 2, self.height() / 2 - 18)
        bob = sin(monotonic() * 2.2) * 3
        draw_pixel_heart(painter, QPointF(center.x(), center.y() + bob), 6, "#ffc4e0", outline="#e49ac3",
                         fill_level=.5, inner_color="#fff4fa")
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QColor("#9a6d8d"))
        painter.setFont(QFont("Segoe UI", 10))
        painter.drawText(QRectF(0, center.y() + 30, self.width(), 26), Qt.AlignCenter, self.message)


class TaskBoard(QScrollArea):
    selection_changed = pyqtSignal()
    toggle_requested = pyqtSignal(int, bool)
    edit_requested = pyqtSignal(int)
    delete_requested = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("taskBoard")
        self.setAccessibleName("Görev listesi")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.StrongFocus)
        self.canvas = QWidget()
        self.canvas.setObjectName("taskCanvas")
        self.column = QVBoxLayout(self.canvas)
        self.column.setContentsMargins(2, 4, 6, 4)
        self.column.setSpacing(4)
        self.empty = EmptyState()
        self.column.addWidget(self.empty)
        self.column.addStretch(1)
        self.setWidget(self.canvas)
        self.cards = {}
        self.order = []
        self.selected_id = None
        self.first_render = True

    # ---- rendering ----------------------------------------------------------
    def set_tasks(self, visible, all_ids, empty_message):
        visible_ids = [task.id for task in visible]
        stagger = self.first_render
        for index, task in enumerate(visible):
            card = self.cards.get(task.id)
            if card is None:
                card = self.cards[task.id] = TaskCard(task)
                card.clicked.connect(self.select)
                card.double_clicked.connect(self.edit_requested)
                card.toggle_requested.connect(self.toggle_requested)
                card.play_enter(delay=min(index, 10) * 45 if stagger else 0, grow=not stagger)
            else:
                card.set_task(task)
                if card.leaving or card.isHidden():
                    card.show()
                    card.play_enter()
            card.show()
        for task_id, card in list(self.cards.items()):
            if task_id in visible_ids or card.leaving:
                continue
            gone = task_id not in all_ids
            delay = 520 if monotonic() - card.toggled_at < .6 else 0
            card.play_leave(lambda task_id=task_id, gone=gone: self._finish_leave(task_id, gone), delay)
        if self.selected_id not in visible_ids:
            self.selected_id = None
        self.first_render = False
        self._reorder(visible_ids)
        self.empty.set_message(empty_message)
        self.empty.setVisible(not visible_ids)
        self._paint_selection()
        self.selection_changed.emit()

    def _reorder(self, visible_ids):
        previous = [task_id for task_id in self.order if task_id in self.cards]
        order = list(visible_ids)
        for index, task_id in enumerate(previous):
            card = self.cards[task_id]
            if task_id not in visible_ids and card.leaving and not card.isHidden():
                order.insert(min(index, len(order)), task_id)
        current = [self.column.itemAt(i).widget() for i in range(self.column.count())]
        wanted = [self.cards[task_id] for task_id in order]
        if [widget for widget in current if isinstance(widget, TaskCard)] != wanted:
            for card in wanted:
                self.column.removeWidget(card)
            for index, card in enumerate(wanted):
                self.column.insertWidget(index, card)
        self.order = order

    def _finish_leave(self, task_id, gone):
        card = self.cards.get(task_id)
        if card is None or not card.leaving:
            return
        if gone:
            self.column.removeWidget(card)
            del self.cards[task_id]
            card.deleteLater()
        else:
            card.hide()
        self.order = [other for other in self.order if other != task_id or not gone]

    # ---- selection ------------------------------------------------------------
    def select(self, task_id):
        self.selected_id = task_id
        self.setFocus(Qt.MouseFocusReason)
        self._paint_selection()
        card = self.cards.get(task_id)
        if card:
            self.ensureWidgetVisible(card, 0, 8)
        self.selection_changed.emit()

    def clear_selection(self):
        self.selected_id = None
        self._paint_selection()
        self.selection_changed.emit()

    def _paint_selection(self):
        for task_id, card in self.cards.items():
            card.selected = task_id == self.selected_id
            card.focused = self.hasFocus()
            card.update()

    def visible_ids(self):
        return [task_id for task_id in self.order if task_id in self.cards and not self.cards[task_id].leaving]

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._paint_selection()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._paint_selection()

    def keyPressEvent(self, event):
        ids = self.visible_ids()
        key = event.key()
        if key in (Qt.Key_Up, Qt.Key_Down) and ids:
            if self.selected_id in ids:
                step = -1 if key == Qt.Key_Up else 1
                index = max(0, min(len(ids) - 1, ids.index(self.selected_id) + step))
            else:
                index = 0 if key == Qt.Key_Down else len(ids) - 1
            self.select(ids[index])
        elif key == Qt.Key_Space and self.selected_id in ids:
            card = self.cards[self.selected_id]
            self.toggle_requested.emit(card.task.id, not card.task.completed)
        elif key in (Qt.Key_Return, Qt.Key_Enter) and self.selected_id in ids:
            self.edit_requested.emit(self.selected_id)
        elif key == Qt.Key_Delete and self.selected_id in ids:
            self.delete_requested.emit(self.selected_id)
        else:
            super().keyPressEvent(event)
