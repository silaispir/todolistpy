from pathlib import Path


def get_style_sheet():
    icons = (Path(__file__).parent / "public" / "icons").as_posix()
    return """
        QWidget {
            color: #3b2240;
            font-family: 'Segoe UI', sans-serif;
            font-size: 14px;
        }
        QDialog { background: #fff4f9; }
        #hero {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ffe3f1, stop:1 #ffd0e8);
            border: 2px solid #efb1d3;
            border-bottom: 5px solid #e59cc5;
            border-radius: 22px;
        }
        #tagline { color: #8a5579; }
        #card {
            background: #fffdfe;
            border: 2px solid #f3c4dd;
            border-bottom: 5px solid #ecb2d2;
            border-radius: 18px;
        }
        #eyebrow {
            color: #c14f8c;
            font-family: 'Lucida Console', monospace;
            font-size: 12px;
            font-weight: bold;
            letter-spacing: 1px;
        }
        #panelTitle { font-size: 21px; font-weight: bold; color: #7d2a5a; }
        #summary, #notice { color: #8a6582; }
        #taskBoard, #taskCanvas { background: transparent; }
        QLineEdit, QComboBox, QDateEdit {
            min-height: 24px;
            padding: 5px 12px;
            color: #3b2240;
            border: 2px solid #f1c6de;
            border-radius: 14px;
            background: #fffafd;
            selection-background-color: #fad3e9;
            selection-color: #3b2240;
        }
        QLineEdit:hover, QComboBox:hover, QDateEdit:hover { border-color: #e9a4ca; }
        QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
            border: 2px solid #d4609f;
            background: #ffffff;
        }
        QComboBox::drop-down, QDateEdit::drop-down {
            width: 26px;
            border: 0;
            background: transparent;
        }
        QComboBox::down-arrow, QDateEdit::down-arrow {
            image: url("$ICONS/desktop-chevron.png");
            width: 11px;
            height: 8px;
        }
        QCheckBox { spacing: 7px; color: #6d3a5f; font-weight: bold; }
        QCheckBox::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #d891b9;
            border-radius: 6px;
            background: #fff5fb;
        }
        QCheckBox::indicator:hover { border-color: #c45a95; }
        QCheckBox::indicator:checked {
            image: url("$ICONS/check.png");
            background: #f06aac;
            border-color: #c94b8b;
        }
        QComboBox QAbstractItemView {
            background: #fff7fc;
            border: 2px solid #f1c6de;
            selection-background-color: #ffd3e8;
            selection-color: #3b2240;
            outline: 0;
        }
        QLineEdit:disabled, QDateEdit:disabled { color: #a08a9a; background: #f7eef3; }
        QPushButton {
            min-height: 24px;
            padding: 5px 14px;
            color: #5a1f45;
            background: #ffb3d6;
            border: 2px solid #ee8fbf;
            border-bottom: 5px solid #e07bb0;
            border-radius: 14px;
            font-weight: bold;
        }
        QPushButton:hover { background: #ffc6e1; }
        QPushButton:pressed {
            background: #f99dc9;
            border-bottom: 2px solid #e07bb0;
            margin-top: 3px;
        }
        QPushButton:focus { border-color: #c2558f; }
        QPushButton:disabled {
            color: #b59bad;
            background: #fbf1f7;
            border-color: #f1dbe8;
            border-bottom-color: #ecd2e1;
        }
        #heroAction {
            color: #fff5fb;
            background: #d94f97;
            border-color: #c43f84;
            border-bottom-color: #9e2f69;
        }
        #heroAction:hover { background: #e766aa; }
        #heroAction:pressed { background: #c94489; }
        #quiet:enabled { background: #fff3f9; border-color: #f0c0db; border-bottom-color: #e8aacd; }
        #quiet:hover { background: #ffe6f2; }
        #danger:enabled {
            color: #a32358;
            background: #ffe9ee;
            border-color: #f6b9c9;
            border-bottom-color: #ec9fb4;
        }
        #danger:hover { background: #ffd9e2; }
        QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
        QScrollBar::handle:vertical { background: #f3bcd9; border-radius: 4px; min-height: 30px; }
        QScrollBar::handle:vertical:hover { background: #e99cc6; }
        QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
        QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
        QToolTip {
            color: #5a1f45;
            background: #fff5fb;
            border: 2px solid #f1b4d5;
            border-radius: 8px;
            padding: 4px;
        }
        QCalendarWidget QWidget { alternate-background-color: #fff1f8; }
    """.replace("$ICONS", icons)
