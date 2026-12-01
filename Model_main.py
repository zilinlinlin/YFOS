
import time

from Controller.Model_API import Model_API


def main():
    model = Model_API()

    try:
        print("Model connected to Controller.")

        time.sleep(2)

        print("Sending test message...")
        model.send_request("Hello from Model!")

        while True:
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nShutting down Model...")

    finally:
        model.close()
        print("Model stopped.")


if __name__ == "__main__":
    main()
