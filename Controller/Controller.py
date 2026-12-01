import socket
import threading

from Controller.constants import HOST, PORT_VIEW, PORT_MODEL

class Controller:
    def __init__(self):
        # connect to sockets
        sock_view = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_view.bind((HOST, PORT_VIEW))
        sock_view.listen(5)

        sock_model = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_model.bind((HOST, PORT_MODEL))
        sock_model.listen(5)

        # thread sockets
        thread_view = threading.Thread(target=self.serve_socket, args=(sock_view,))
        thread_model = threading.Thread(target=self.serve_socket, args=(sock_model,))

    def serve_socket(sock):
        while True:
            conn, addr = sock.accept()
            print(f"Connected from {addr}")
            # Handle client here
            conn.close()