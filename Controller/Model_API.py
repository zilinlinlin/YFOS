import json
import socket

from Controller.constants import SERVER_HOST, PORT_MODEL


class Model_API:
    """The Model's connection to the Controller.

    serve(handler) reads one JSON request per line, passes it to handler
    (normally Model.handle_request) and sends back the reply as one JSON line.
    """

    def __init__(self):
        self.sock = socket.create_connection((SERVER_HOST, PORT_MODEL))
        self.reader = self.sock.makefile("r", encoding="utf-8", newline="\n")
        self.running = True

    def serve(self, handler):
        while self.running:
            try:
                line = self.reader.readline()
            except OSError:
                break
            if not line:
                print("Controller disconnected")
                break
            try:
                reply = handler(json.loads(line))
            except json.JSONDecodeError:
                reply = {"ok": False, "error": "Request was not valid JSON"}
            try:
                self.sock.sendall((json.dumps(reply) + "\n").encode("utf-8"))
            except OSError:
                break
        self.running = False

    def close(self):
        self.running = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()
