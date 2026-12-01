import socket
import threading

from Controller.constants import SERVER_HOST, PORT_MODEL

class Model_API:
    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.sock.connect((SERVER_HOST, PORT_MODEL))

        self.running = True

        # Start listening thread
        self.listen_thread = threading.Thread(target=self.listen,daemon=True)

        self.listen_thread.start()

    def send_request(self, request):
        try:
            self.sock.sendall(request.encode())

        except OSError as e:
            print(f"Error sending request: {e}")

    def listen(self):
        while self.running:
            try:
                data = self.sock.recv(4096)

                if not data:
                    print("Controller disconnected")
                    break

                response = data.decode()

                # Handle incoming response
                self.handle_response(response)

            except OSError as e:
                if self.running:
                    print(f"Error receiving data: {e}")
                break

        self.running = False

    def handle_response(self, response):
        print(f"Received: {response}")

        # Process response here

    def close(self):
        self.running = False

        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        self.sock.close()

        self.listen_thread.join(timeout=1)