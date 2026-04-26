import socket
import threading
from typing import Callable

TCP_PORT = 50001


class TCPServer(threading.Thread):
    def __init__(self, own_ip: str, on_new_connection: Callable[[socket.socket, str], None]):
        super().__init__(daemon=True)
        self.own_ip = own_ip
        self.on_new_connection = on_new_connection

    def run(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((self.own_ip, TCP_PORT))
        server_sock.listen(10)

        while True:
            try:
                conn, addr = server_sock.accept()
                t = threading.Thread(
                    target=self.on_new_connection,
                    args=(conn, addr[0]),
                    daemon=True
                )
                t.start()
            except Exception:
                break
