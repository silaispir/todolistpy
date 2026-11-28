import sqlite3
import sys
from pathlib import Path

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication, QMessageBox

from app import TodoApp


def main():
    application = QApplication(sys.argv)
    application.setApplicationName("Pixel Pink")
    application.setOrganizationName("Pixel Pink")
    application.setWindowIcon(QIcon(str(Path(__file__).parent / "public" / "heart.png")))
    try:
        window = TodoApp()
    except (OSError, sqlite3.Error) as error:
        QMessageBox.critical(None, "Pixel Pink açılamadı", str(error))
        return 1
    window.show()
    return application.exec_()


if __name__ == "__main__":
    sys.exit(main())
