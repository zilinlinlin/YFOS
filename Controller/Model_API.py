import socket

from Controller.constants import HOST, PORT_MODEL

class Model_API:
    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.sock.settimeout(5)
        self.sock.connect((HOST, PORT_MODEL))

    def send_request(self, request):
        try:
            # Send request
            self.sock.sendall((request + "\n").encode())

            # Receive response until newline
            response = bytearray()

            while True:
                data = self.sock.recv(1024)

                if not data:
                    raise ConnectionError(
                        "Controller disconnected"
                    )

                response.extend(data)

                if b"\n" in response:
                    break

            return response.split(b"\n", 1)[0].decode()

        except socket.timeout:
            raise TimeoutError("Request timed out")

        except OSError as e:
            raise ConnectionError(
                f"Socket communication failed: {e}"
            ) from e

    def close(self):
        self.sock.close()