import socket

from Controller.constants import HOST, PORT_MODEL

class Model_API:
    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((HOST, PORT_MODEL))
        self.sock.settimeout(5)

    def send_request(self, request):
        self.sock.sendall(request.encode())
        response = self.sock.recv(4096)
        return response.decode()

    def close(self):
        self.sock.close()