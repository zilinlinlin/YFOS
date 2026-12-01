
from Controller.Controller import Controller


def main():
    controller = Controller()

    try:
        print("Starting Controller...")
        controller.start()

    except KeyboardInterrupt:
        print("\nShutting down Controller...")

    finally:
        controller.close()
        print("Controller stopped.")


if __name__ == "__main__":
    main()
