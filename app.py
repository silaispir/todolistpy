import sqlite3
from datetime import date
from pathlib import Path

from PyQt5.QtCore import QDate, QSettings, QSignalBlocker, QStandardPaths, Qt
from PyQt5.QtGui import QBrush, QColor
from PyQt5.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDateEdit, QDialog,
    QDialogButtonBox, QFormLayout, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from pixel_widgets import FocusClock, PixelHeart
from styles import get_style_sheet
from task_store import CATEGORIES, PRIORITIES, PRIORITY_RANK, TaskStore


def heading(text, style="eyebrow"):
    label = QLabel(text)
    label.setObjectName(style)
    return label


def card():
    panel = QFrame()
    panel.setObjectName("card")
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(15, 14, 15, 14)
    return panel, layout


def searchable(text):
    return text.translate(str.maketrans({"I": "ı", "İ": "i"})).casefold()


class TaskEditor(QDialog):
    def __init__(self, parent, task=None, title="", category=None):
        super().__init__(parent)
        self.setWindowTitle("Görevi düzenle" if task else "Yeni görev")
        self.setMinimumWidth(390)
        self.title_input = QLineEdit(task.title if task else title)
        self.title_input.setMaxLength(120)
        self.category_input = QComboBox()
        self.category_input.addItems(CATEGORIES)
        self.category_input.setCurrentText(task.category if task else category or CATEGORIES[0])
        self.priority_input = QComboBox()
        for key, label in PRIORITIES.items():
            self.priority_input.addItem(label, key)
        self.priority_input.setCurrentIndex(self.priority_input.findData(task.priority if task else "normal"))

        self.has_date = QCheckBox("Tarih belirle")
        self.due_input = QDateEdit(QDate.currentDate())
        self.due_input.setCalendarPopup(True)
        self.due_input.setDisplayFormat("dd.MM.yyyy")
        self.due_input.setAccessibleName("Son tarih")
        if task and task.due_date:
            self.has_date.setChecked(True)
            self.due_input.setDate(QDate(task.due_date.year, task.due_date.month, task.due_date.day))
        self.due_input.setEnabled(self.has_date.isChecked())
        self.has_date.toggled.connect(self.due_input.setEnabled)
        due_layout = QHBoxLayout()
        due_layout.addWidget(self.has_date)
        due_layout.addWidget(self.due_input, 1)

        form = QFormLayout()
        form.addRow("&Görev adı", self.title_input)
        form.addRow("&Kategori", self.category_input)
        form.addRow("&Öncelik", self.priority_input)
        form.addRow("Son tarih", due_layout)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        save = buttons.button(QDialogButtonBox.Save)
        save.setText("Kaydet")
        save.setEnabled(bool(self.title_input.text().strip()))
        buttons.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        self.title_input.textChanged.connect(lambda text: save.setEnabled(bool(text.strip())))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.title_input.setFocus()
        self.title_input.selectAll()

    def values(self):
        return (
            self.title_input.text(), self.category_input.currentText(), self.priority_input.currentData(),
            self.due_input.date().toPyDate() if self.has_date.isChecked() else None,
        )


class TodoApp(QWidget):
    def __init__(self, store=None, settings=None):
        super().__init__()
        self.setObjectName("board")
        self.setWindowTitle("Pixel Pink · Görev panosu")
        self.resize(965, 710)
        self.setMinimumSize(760, 640)
        data_dir = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
        self.store = store if store is not None else TaskStore(data_dir / "pixel-pink.sqlite")
        self.settings = settings if settings is not None else QSettings()
        self.tasks = {}
        self.setStyleSheet(get_style_sheet())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 19, 20, 19)
        layout.setSpacing(15)
        layout.addWidget(self.make_hero())
        body = QHBoxLayout()
        body.setSpacing(15)
        body.addWidget(self.make_sidebar())
        body.addWidget(self.make_task_panel(), 1)
        layout.addLayout(body, 1)
        self.render_board()

    def make_hero(self):
        hero = QFrame()
        hero.setObjectName("hero")
        intro = QVBoxLayout()
        intro.setSpacing(7)
        intro.addWidget(heading("PIXEL PINK"))
        intro.addWidget(heading("Görev panosu", "heroTitle"))
        intro.addWidget(QLabel("Aklındakileri yaz, birer birer tamamla."))
        actions = QHBoxLayout()
        add = QPushButton("＋ Yeni görev")
        add.setObjectName("heroAction")
        add.clicked.connect(lambda: self.edit_task())
        self.motion = QCheckBox("Animasyon")
        self.motion.setChecked(self.settings.value("animateMascot", True, type=bool))
        self.motion.toggled.connect(self.set_motion)
        actions.addWidget(add)
        actions.addWidget(self.motion)
        actions.addStretch()
        intro.addSpacing(4)
        intro.addLayout(actions)
        self.mascot = PixelHeart()
        self.mascot.set_motion(self.motion.isChecked())
        layout = QHBoxLayout(hero)
        layout.setContentsMargins(18, 10, 10, 10)
        layout.setSpacing(20)
        layout.addLayout(intro, 3)
        layout.addWidget(self.mascot, 2)
        return hero

    def make_sidebar(self):
        wrapper = QWidget()
        wrapper.setFixedWidth(208)
        sidebar = QVBoxLayout(wrapper)
        sidebar.setContentsMargins(0, 0, 0, 0)
        sidebar.setSpacing(12)
        progress, layout = card()
        layout.addWidget(heading("İLERLEME"))
        self.summary = QLabel()
        self.summary.setObjectName("summary")
        layout.addWidget(self.summary)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Tamamlanma yüzdesi")
        layout.addWidget(self.progress)
        sidebar.addWidget(progress)

        filters, layout = card()
        layout.addWidget(heading("GÖRÜNÜM"))
        self.category_filter = QComboBox()
        self.category_filter.setAccessibleName("Kategori filtresi")
        self.category_filter.addItems(("Tüm kategoriler", *CATEGORIES))
        self.category_filter.currentIndexChanged.connect(self.render_board)
        self.status_filter = QComboBox()
        self.status_filter.setAccessibleName("Görev durumu")
        self.status_filter.addItems(("Tüm görevler", "Açık", "Bugün", "Gecikenler", "Tamamlananlar"))
        self.status_filter.currentIndexChanged.connect(self.render_board)
        layout.addWidget(self.category_filter)
        layout.addWidget(self.status_filter)
        sidebar.addWidget(filters)
        sidebar.addWidget(FocusClock(self.settings))
        sidebar.addStretch()
        return wrapper

    def make_task_panel(self):
        panel, layout = card()
        layout.addWidget(heading("Görevler", "panelTitle"))
        composer = QHBoxLayout()
        self.task_input = QLineEdit()
        self.task_input.setMaxLength(120)
        self.task_input.setPlaceholderText("Yeni bir görev yaz…")
        self.task_input.setAccessibleName("Yeni görev")
        self.task_input.returnPressed.connect(self.add_task)
        add = QPushButton("Ekle")
        add.clicked.connect(self.add_task)
        composer.addWidget(self.task_input, 1)
        composer.addWidget(add)
        layout.addLayout(composer)

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setAccessibleName("Görev ara")
        self.search.setPlaceholderText("Görev ara…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.render_board)
        self.sort = QComboBox()
        self.sort.setAccessibleName("Görev sıralaması")
        self.sort.addItems(("En yeni", "Son tarihe göre", "Önceliğe göre"))
        self.sort.currentIndexChanged.connect(self.render_board)
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(self.sort)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(("Görev", "Kategori", "Öncelik", "Son tarih"))
        self.table.setAccessibleName("Görev listesi")
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(37)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.itemChanged.connect(self.toggle_task_status)
        self.table.itemSelectionChanged.connect(self.update_actions)
        self.table.cellDoubleClicked.connect(lambda _row, _column: self.edit_selected())
        layout.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.notice = QLabel()
        self.notice.setObjectName("notice")
        self.notice.setWordWrap(True)
        self.edit_button = QPushButton("Düzenle")
        self.edit_button.setObjectName("quiet")
        self.edit_button.clicked.connect(self.edit_selected)
        self.delete_button = QPushButton("Sil")
        self.delete_button.setObjectName("danger")
        self.delete_button.clicked.connect(self.delete_selected)
        footer.addWidget(self.notice, 1)
        footer.addWidget(self.edit_button)
        footer.addWidget(self.delete_button)
        layout.addLayout(footer)
        return panel

    def set_motion(self, enabled):
        self.settings.setValue("animateMascot", enabled)
        self.mascot.set_motion(enabled)

    def visible_tasks(self, tasks):
        category = self.category_filter.currentText()
        query = searchable(self.search.text().strip())
        status = self.status_filter.currentIndex()
        today = date.today()
        matches = (
            lambda task: True,
            lambda task: not task.completed,
            lambda task: not task.completed and task.due_date == today,
            lambda task: not task.completed and task.due_date is not None and task.due_date < today,
            lambda task: task.completed,
        )[status]
        tasks = [task for task in tasks if (category == "Tüm kategoriler" or task.category == category)
                 and query in searchable(task.title) and matches(task)]
        sort = self.sort.currentIndex()
        if sort == 1:
            tasks.sort(key=lambda task: (task.due_date is None, task.due_date))
        elif sort == 2:
            tasks.sort(key=lambda task: PRIORITY_RANK[task.priority])
        return tasks

    def render_board(self, *_args):
        selected = self.selected_task()
        tasks = self.store.list_tasks()
        self.tasks = {task.id: task for task in tasks}
        done = sum(task.completed for task in tasks)
        self.summary.setText(f"{done} / {len(tasks)} görev tamamlandı")
        self.progress.setValue(round(100 * done / len(tasks)) if tasks else 0)
        current_rows = self.visible_tasks(tasks)
        blocker = QSignalBlocker(self.table)
        self.table.setRowCount(len(current_rows))
        self.table.clearSelection()
        for row, task in enumerate(current_rows):
            title = QTableWidgetItem(task.title)
            title.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
            title.setData(Qt.UserRole, task.id)
            title.setCheckState(Qt.Checked if task.completed else Qt.Unchecked)
            font = title.font()
            font.setStrikeOut(task.completed)
            title.setFont(font)
            self.table.setItem(row, 0, title)
            for column, value in enumerate((
                task.category, PRIORITIES[task.priority],
                task.due_date.strftime("%d.%m.%Y") if task.due_date else "—",
            ), start=1):
                cell = QTableWidgetItem(value)
                cell.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                if (column == 2 and task.priority == "high") or (
                    column == 3 and not task.completed and task.due_date and task.due_date < date.today()
                ):
                    cell.setForeground(QBrush(QColor("#a32358")))
                self.table.setItem(row, column, cell)
            if selected and selected.id == task.id:
                self.table.selectRow(row)
        del blocker
        self.notice.setText(f"{len(current_rows)} görev gösteriliyor" if tasks else "İlk görevini ekle.")
        self.update_actions()

    def selected_task(self):
        rows = self.table.selectedItems()
        title = self.table.item(rows[0].row(), 0) if rows else None
        return self.tasks.get(title.data(Qt.UserRole)) if title else None

    def update_actions(self):
        selected = self.selected_task() is not None
        self.edit_button.setEnabled(selected)
        self.delete_button.setEnabled(selected)

    def write_task(self, operation, *args, message):
        try:
            operation(*args)
            self.render_board()
        except (sqlite3.Error, ValueError) as error:
            QMessageBox.warning(self, "Görev kaydedilemedi", str(error))
            return False
        self.notice.setText(message)
        return True

    def default_category(self):
        return self.category_filter.currentText() if self.category_filter.currentIndex() else CATEGORIES[0]

    def add_task(self):
        title = self.task_input.text()
        if not title.strip():
            self.task_input.setFocus()
            return
        if self.write_task(self.store.save, title, self.default_category(), "normal", None, message="Görev kaydedildi."):
            self.task_input.clear()

    def edit_task(self, task=None):
        editor = TaskEditor(self, task, self.task_input.text(), self.default_category())
        if editor.exec_() == QDialog.Accepted:
            self.write_task(self.store.save, *editor.values(), task.id if task else None, message="Görev kaydedildi.")

    def edit_selected(self):
        task = self.selected_task()
        if task:
            self.edit_task(task)

    def toggle_task_status(self, item):
        task = self.tasks.get(item.data(Qt.UserRole))
        if task is None:
            return
        completed = item.checkState() == Qt.Checked
        if self.write_task(self.store.set_completed, task.id, completed,
                           message="Görev tamamlandı!" if completed else "Görev yeniden açıldı."):
            if completed:
                self.mascot.celebrate()

    def delete_selected(self):
        task = self.selected_task()
        if task and QMessageBox.question(
            self, "Görevi sil", f"“{task.title}” silinsin mi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        ) == QMessageBox.Yes:
            self.write_task(self.store.delete, task.id, message="Görev silindi.")

    def closeEvent(self, event):
        self.store.close()
        super().closeEvent(event)
