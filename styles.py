def get_style_sheet():
    return """
        QWidget {
            background-color: #2c2a4a; /* Koyu mor arkaplan */
            color: #f8f8f2; /* Açık renk metin */
            font-family: 'Lucida Console', Courier, monospace;
            font-size: 16px;
        }
        QLineEdit {
            background-color: #4a4676;
            border: 2px solid #bd93f9; /* Parlak mor kenarlık */
            border-radius: 10px;
            padding: 10px;
            color: #f8f8f2;
        }
        QPushButton {
            background-color: #ff79c6; /* Canlı pembe */
            color: #2c2a4a;
            border: none;
            border-radius: 10px;
            padding: 10px 20px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #ff92d0;
        }
        QPushButton#deleteButton {
            background-color: #ff5555; /* Kırmızı */
            font-size: 14px;
            padding: 5px;
        }
        QPushButton#deleteButton:hover {
            background-color: #ff6e6e;
        }
        QListWidget {
            background-color: #4a4676;
            border: 2px solid #bd93f9;
            border-radius: 10px;
        }
        QListWidget::item {
            padding: 15px;
            border: none;
        }
        QListWidget::item:hover {
            background-color: #625d9d;
        }
        /* Tamamlanmamış görevler için özel stil */
        QLabel[completed="false"] {
            color: #ff5555; /* Kırmızı */
            text-decoration: none;
        }
        /* Tamamlanmış görevler için özel stil */
        QLabel[completed="true"] {
            color: #50fa7b; /* Yeşil */
            text-decoration: line-through;
        }
    """ 