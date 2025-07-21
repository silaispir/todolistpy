import sys
from PyQt5.QtWidgets import QApplication
from app import TodoApp

if __name__ == '__main__':

    #sadsadasdasdsa
    print("herlelel")
    app = QApplication(sys.argv)
    todo_app = TodoApp()
    todo_app.show()
    sys.exit(app.exec_()) 