from pathlib import Path


def get_style_sheet():
    icons = (Path(__file__).parent / "public" / "icons").as_posix()
    return """
        QWidget {
            color: #352037;
            font-family: 'Segoe UI', sans-serif;
            font-size: 14px;
        }
        #board, QDialog { background: #fff4f8; }
        #hero { background: #ffd9eb; border: 2px solid #352037; }
        #heroTitle {
            color: #9a2a61;
            font-family: 'Lucida Console', monospace;
            font-size: 31px;
            font-weight: bold;
        }
        #card { border: 2px solid #352037; background: #fffbfd; }
        #eyebrow { color: #83395f; font-family: 'Lucida Console', monospace; font-weight: bold; }
        #panelTitle { font-size: 21px; font-weight: bold; }
        #summary, #notice { color: #74516c; }
        #clockDisplay {
            font-family: 'Lucida Console', monospace;
            font-size: 21px;
            font-weight: bold;
            color: #8a3265;
            padding: 4px 0;
        }
        QLineEdit, QComboBox, QDateEdit {
            min-height: 24px;
            padding: 5px 8px;
            color: #352037;
            border: 1px solid #c493b4;
            background: #fffafd;
            selection-background-color: #fad3e9;
            selection-color: #352037;
        }
        QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QPushButton:focus {
            border: 2px solid #a33471;
        }
        QComboBox::drop-down, QDateEdit::drop-down {
            width: 24px;
            border-left: 1px solid #e2b8d0;
            background: #fff0f7;
        }
        QComboBox::down-arrow, QDateEdit::down-arrow {
            image: url("$ICONS/desktop-chevron.png");
            width: 11px;
            height: 8px;
        }
        QCheckBox::indicator, QTableView::indicator {
            width: 15px;
            height: 15px;
            border: 1px solid #b07a9c;
            background: #fff5fb;
        }
        QCheckBox::indicator:checked, QTableView::indicator:checked {
            image: url("$ICONS/check.png");
            background: #a44779;
            border-color: #8b3768;
        }
        QComboBox QAbstractItemView { background: #fff7fc; selection-background-color: #f2bfdc; }
        QLineEdit:disabled, QDateEdit:disabled { color: #8e7488; background: #f4eaf0; }
        QPushButton {
            min-height: 24px;
            padding: 5px 10px;
            color: #352037;
            background: #f9aad0;
            border: 2px solid #52304b;
            font-weight: bold;
        }
        QPushButton:hover { background: #ffc4df; }
        QPushButton:pressed { background: #ec8fbd; }
        QPushButton:disabled { color: #967b91; border-color: #e8d3e0; background: #faeff6; }
        #heroAction { color: #fff0f8; background: #502444; }
        #heroAction:hover { background: #72375f; }
        #quiet:enabled { background: #fff0f8; border-color: #c58ab2; }
        #quiet:hover, #danger:hover { background: #f9d9eb; }
        #danger:enabled { color: #872b54; background: #ffe7ed; border-color: #c88da8; }
        QTableWidget {
            background: #fffbfd;
            border: 1px solid #ebc8de;
            gridline-color: #efd8e7;
            alternate-background-color: #fff1f8;
            selection-background-color: #f8cfe6;
            selection-color: #352037;
        }
        QTableWidget::item { padding: 4px; }
        QHeaderView::section {
            color: #683552;
            background: #fae2f0;
            padding: 7px 4px;
            border: 0;
            border-bottom: 1px solid #ebc8de;
            font-weight: bold;
        }
        QProgressBar {
            color: #46213d;
            background: #fbe3f0;
            border: 1px solid #dba4c4;
            text-align: center;
            min-height: 18px;
            font-weight: bold;
        }
        QProgressBar::chunk { background: #ed88bb; }
    """.replace("$ICONS", icons)
