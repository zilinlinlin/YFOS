import threading
import time

from Controller.Controller import Controller
from Controller.Model_API import Model_API
from Controller.View_API import View_API

def main():

    # Create Controller
    controller = Controller()

    # Start Controller in a separate thread
    controller_thread = threading.Thread(
        target=controller.start,
        daemon=True
    )
    controller_thread.start()

    time.sleep(1)

    # Connect View first (Controller accepts View first)
    view = View_API()

    time.sleep(1)

    # Connect Model
    model = Model_API()

    time.sleep(1)

    # Send test message
    print("Model: Sending test message...")
    model.send_request("Hello from Model!")

    time.sleep(1)

    model.close()
    view.close()
    controller.close()

    controller_thread.join(timeout=2)

    print("Application terminated.")

if __name__ == "__main__":
    main()