
import time

from Controller.View_API import View_API


def main():
    view = View_API()

    try:
        print("View connected to Controller.")

        while True:
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nShutting down View...")

    finally:
        view.close()
        print("View stopped.")


if __name__ == "__main__":
    main()
