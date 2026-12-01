import json
import socket
import threading

from Controller.constants import SERVER_HOST, PORT_VIEW


class View_API:
    """The View's connection to the Controller.

    Messages are one JSON object per line:
        request:  {"action": "get_customers", "args": {}}
        reply:    {"ok": true, "result": [...]}   or   {"ok": false, "error": "..."}
    send_request() sends one request and waits for its reply.
    """

    def __init__(self, timeout=10):
        self.sock = socket.create_connection((SERVER_HOST, PORT_VIEW))
        self.sock.settimeout(timeout)
        self.reader = self.sock.makefile("r", encoding="utf-8", newline="\n")
        self.lock = threading.Lock()  # one request at a time

    def send_request(self, action, **args):
        message = json.dumps({"action": action, "args": args}) + "\n"
        with self.lock:
            try:
                self.sock.sendall(message.encode("utf-8"))
                line = self.reader.readline()
            except socket.timeout:
                raise TimeoutError(f"No reply to '{action}' - is the Model running?")
            except OSError as error:
                raise ConnectionError(f"Lost connection to the Controller: {error}") from error
        if not line:
            raise ConnectionError("Controller disconnected")
        return json.loads(line)

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()
