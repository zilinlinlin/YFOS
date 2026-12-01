"""Run the whole app in one go: Controller, Model and View (GUI).

Each part still talks to the others only through the sockets.
"""
import sys
import threading

from PyQt6.QtWidgets import QApplication

from Controller.Controller import Controller
from Controller.Model_API import Model_API
from Controller.View_API import View_API
from Model.Model import Model
from View.main_window import MainWindow
from View.view_client import ControllerClient


def main():
    controller = Controller()
    threading.Thread(target=controller.start, daemon=True).start()

    view_api = View_API()

    model_api = Model_API()
    threading.Thread(target=model_api.serve, args=(Model().handle_request,),
                     daemon=True).start()

    app = QApplication(sys.argv)
    window = MainWindow(ControllerClient(view_api))
    window.show()
    code = app.exec()

    view_api.close()
    model_api.close()
    controller.close()
    sys.exit(code)


if __name__ == "__main__":
    main()
