import socket
import threading
from typing import Callable
from .protocol import read_frame, pack_message, MSG_CHAT, MSG_NAME, MSG_HISTORY, MSG_HISTORY_REQ


class Peer(threading.Thread):
    def __init__(self, sock: socket.socket, ip: str, name: str, on_message: Callable, on_disconnect: Callable):
        super().__init__(daemon=True)
        self.sock = sock
        self.ip = ip
        self.name = name
        self.on_message = on_message
        self.on_disconnect = on_disconnect
        self._send_lock = threading.Lock()

    def run(self):
        try:
            while True:
                msg_type, payload = read_frame(self.sock)
                if msg_type == MSG_NAME:
                    self.name = payload
                    self.on_message({"type": MSG_NAME, "peer": self, "payload": payload})
                elif msg_type == MSG_CHAT:
                    self.on_message({"type": MSG_CHAT, "peer": self, "payload": payload})
                elif msg_type == MSG_HISTORY:
                    self.on_message({"type": MSG_HISTORY, "peer": self, "payload": payload})
                elif msg_type == MSG_HISTORY_REQ:
                    self.on_message({"type": MSG_HISTORY_REQ, "peer": self, "payload": payload})
        except Exception:
            pass
        finally:
            self.on_disconnect(self)

    def send_chat(self, text: str):
        try:
            with self._send_lock:
                self.sock.sendall(pack_message(MSG_CHAT, text))
        except Exception:
            pass

    def send_name(self, name: str):
        try:
            with self._send_lock:
                self.sock.sendall(pack_message(MSG_NAME, name))
        except Exception:
            pass

    def send_history(self, json_str: str):
        try:
            with self._send_lock:
                self.sock.sendall(pack_message(MSG_HISTORY, json_str))
        except Exception:
            pass

    def send_history_req(self):
        try:
            with self._send_lock:
                self.sock.sendall(pack_message(MSG_HISTORY_REQ, ""))
        except Exception:
            pass
