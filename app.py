import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QListWidget, QListWidgetItem, QHBoxLayout, QLabel
from PyQt5.QtCore import Qt
from styles import get_style_sheet

class TodoApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Yapılacaklar Listesi')
        self.setGeometry(100, 100, 500, 700) # Pencere boyutu büyütüldü

        self.setStyleSheet(get_style_sheet())

        self.layout = QVBoxLayout(self)

        self.task_input = QLineEdit(self)
        self.task_input.setPlaceholderText("Yeni görev ekle...")
        self.layout.addWidget(self.task_input)

        self.add_button = QPushButton('Ekle', self)
        self.layout.addWidget(self.add_button)
        self.add_button.clicked.connect(self.add_task)
        self.task_input.returnPressed.connect(self.add_task)

        self.task_list = QListWidget(self)
        self.layout.addWidget(self.task_list)
        self.task_list.itemChanged.connect(self.toggle_task_status)

        self.delete_button = QPushButton('Seçileni Sil', self)
        self.layout.addWidget(self.delete_button)
        self.delete_button.hide()

    def add_task(self):
        task_text = self.task_input.text().strip()
        if task_text:
            item = QListWidgetItem()
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            
            widget = QWidget()
            widget_layout = QHBoxLayout(widget)
            
            task_label = QLabel(task_text)
            task_label.setProperty("completed", "false")
            task_label.setStyleSheet("background: transparent;")
            widget_layout.addWidget(task_label)
            widget_layout.addStretch()

            delete_btn = QPushButton("Sil")
            delete_btn.setObjectName("deleteButton") 
            delete_btn.setFixedSize(40, 25)
            delete_btn.clicked.connect(lambda: self.delete_task_item(item))
            widget_layout.addWidget(delete_btn)
            
            widget_layout.setContentsMargins(0, 0, 0, 0)
            widget.setLayout(widget_layout)
            
            item.setSizeHint(widget.sizeHint())
            self.task_list.addItem(item)
            self.task_list.setItemWidget(item, widget)
            
            self.task_input.clear()

    def delete_task_item(self, item):
        self.task_list.takeItem(self.task_list.row(item))

    def toggle_task_status(self, item):
        widget = self.task_list.itemWidget(item)
        task_label = widget.findChild(QLabel)
        font = task_label.font()
        
        if item.checkState() == Qt.Checked:
            task_label.setProperty("completed", "true")
            font.setStrikeOut(True)
        else:
            task_label.setProperty("completed", "false")
            font.setStrikeOut(False)
        
        task_label.setFont(font)
        task_label.style().polish(task_label) 