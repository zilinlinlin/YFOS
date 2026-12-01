"""Start the Model and answer requests from the Controller."""
from Controller.Model_API import Model_API
from Model.Model import Model


def main():
    model = Model()
    model_api = Model_API()
    print("Model connected to Controller. Waiting for requests...")
    try:
        model_api.serve(model.handle_request)
    except KeyboardInterrupt:
        print("\nShutting down Model...")
    finally:
        model_api.close()
        print("Model stopped.")


if __name__ == "__main__":
    main()
