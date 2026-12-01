import socket
import threading

from Controller.constants import HOST, PORT_VIEW, PORT_MODEL


class Controller:
    def __init__(self):
        self.view_conn = None
        self.model_conn = None
        self.running = True

        self.sock_view = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock_model = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.sock_view.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock_model.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        self.sock_view.bind((HOST, PORT_VIEW))
        self.sock_model.bind((HOST, PORT_MODEL))

        self.sock_view.listen(1)
        self.sock_model.listen(1)

    def start(self):
        print("Waiting for View...")
        self.view_conn, view_addr = self.sock_view.accept()
        print(f"View connected from {view_addr}")

        print("Waiting for Model...")
        self.model_conn, model_addr = self.sock_model.accept()
        print(f"Model connected from {model_addr}")

        thread_view = threading.Thread(
            target=self.forward,
            args=(self.view_conn, self.model_conn)
        )

        thread_model = threading.Thread(
            target=self.forward,
            args=(self.model_conn, self.view_conn)
        )

        thread_view.start()
        thread_model.start()

        thread_view.join()
        thread_model.join()

        self.close()
        
    def forward(self, source, destination):
        try:
            while self.running:
                data = source.recv(1024)

                if not data:
                    break

                destination.sendall(data)

        except OSError as e:
            print(f"Socket error: {e}")

        finally:
            self.running = False

    def close(self):
        for conn in (self.view_conn, self.model_conn):
            if conn:
                try:
                    conn.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

                conn.close()

        self.sock_view.close()
        self.sock_model.close()