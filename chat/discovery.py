import socket
import threading
from typing import Callable

UDP_PORT = 50000
BROADCAST_ADDR = "10.10.77.255"


class UDPDiscovery(threading.Thread):
    def __init__(self, own_ip: str, own_name: str, on_peer_discovered: Callable[[str], None]):
        super().__init__(daemon=True)
        self.own_ip = own_ip
        self.own_name = own_name
        self.on_peer_discovered = on_peer_discovered

    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind(("0.0.0.0", UDP_PORT))

        while True:
            try:
                data, addr = sock.recvfrom(1024)
                sender_ip = addr[0]
                if sender_ip != self.own_ip:
                    self.on_peer_discovered(sender_ip)
            except Exception:
                break

    def announce(self):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(self.own_name.encode("utf-8"), (BROADCAST_ADDR, UDP_PORT))
            sock.close()
        except Exception:
            pass
