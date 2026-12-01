"""Start the View (GUI) and connect it to the Controller.

Start order: Controller_main.py, then View_main.py and Model_main.py.
"""
import sys

from PyQt6.QtWidgets import QApplication

from Controller.View_API import View_API
from View.main_window import MainWindow
from View.view_client import ControllerClient


def main():
    view_api = View_API()
    print("View connected to Controller.")

    app = QApplication(sys.argv)
    window = MainWindow(ControllerClient(view_api))
    window.show()
    code = app.exec()

    view_api.close()
    print("View stopped.")
    sys.exit(code)


if __name__ == "__main__":
    main()
