import json
import socket
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from .discovery import UDPDiscovery
from .peer import Peer
from .protocol import MSG_CHAT, MSG_NAME, MSG_HISTORY, MSG_HISTORY_REQ
from .server import TCP_PORT, TCPServer


@dataclass
class Event:
    timestamp: datetime
    kind: str
    peer_name: str
    peer_ip: str
    text: str = ""

    def format(self) -> str:
        ts = self.timestamp.strftime("%H:%M:%S")
        if self.kind == "chat_in":
            return f"[{ts}] <{self.peer_name} ({self.peer_ip})> {self.text}"
        elif self.kind == "chat_out":
            return f"[{ts}] [you] {self.text}"
        elif self.kind == "peer_connected":
            return f"[{ts}] *** {self.peer_name} ({self.peer_ip}) joined"
        elif self.kind == "peer_disconnected":
            return f"[{ts}] *** {self.peer_name} ({self.peer_ip}) left"
        elif self.kind == "history":
            return f"[{ts}] (history) <{self.peer_name} ({self.peer_ip})> {self.text}"
        return f"[{ts}] {self.text}"


class Node:
    def __init__(self, own_ip: str, own_name: str, on_event: Callable[[Event], None]):
        self.own_ip = own_ip
        self.own_name = own_name
        self.on_event = on_event
        self.peers: dict[str, Peer] = {}
        self.peers_lock = threading.Lock()
        self.history: list[Event] = []
        self._first_peer_history_requested = False

    def start(self):
        server = TCPServer(self.own_ip, self._handle_incoming)
        server.start()

        self.discovery = UDPDiscovery(self.own_ip, self.own_name, self._handle_discovered)
        self.discovery.start()
        self.discovery.announce()

    def _handle_discovered(self, peer_ip: str):
        with self.peers_lock:
            if peer_ip in self.peers:
                return

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((peer_ip, TCP_PORT))
        except Exception:
            return

        peer = Peer(sock, peer_ip, peer_ip, self._on_peer_message, self._on_peer_disconnect)
        peer.send_name(self.own_name)

        with self.peers_lock:
            if peer_ip in self.peers:
                sock.close()
                return
            request_history = not self._first_peer_history_requested
            if request_history:
                self._first_peer_history_requested = True
            self.peers[peer_ip] = peer

        if request_history:
            peer.send_history_req()

        peer.start()

        event = Event(
            timestamp=datetime.now(),
            kind="peer_connected",
            peer_name=peer.name,
            peer_ip=peer_ip,
        )
        with self.peers_lock:
            self.history.append(event)
        self.on_event(event)

    def _handle_incoming(self, sock: socket.socket, addr: str):
        peer = Peer(sock, addr, addr, self._on_peer_message, self._on_peer_disconnect)
        peer.send_name(self.own_name)

        with self.peers_lock:
            self.peers[addr] = peer

        peer.start()

    def _on_peer_message(self, msg: dict):
        peer: Peer = msg["peer"]
        msg_type = msg["type"]
        payload = msg["payload"]

        if msg_type == MSG_NAME:
            event = Event(
                timestamp=datetime.now(),
                kind="peer_connected",
                peer_name=peer.name,
                peer_ip=peer.ip,
            )
            with self.peers_lock:
                self.history.append(event)
            self.on_event(event)

        elif msg_type == MSG_CHAT:
            event = Event(
                timestamp=datetime.now(),
                kind="chat_in",
                peer_name=peer.name,
                peer_ip=peer.ip,
                text=payload,
            )
            with self.peers_lock:
                self.history.append(event)
            self.on_event(event)

        elif msg_type == MSG_HISTORY_REQ:
            with self.peers_lock:
                history_copy = list(self.history)
            records = [
                {
                    "ts": e.timestamp.isoformat(),
                    "kind": e.kind,
                    "name": e.peer_name,
                    "ip": e.peer_ip,
                    "text": e.text,
                }
                for e in history_copy
            ]
            peer.send_history(json.dumps(records))

        elif msg_type == MSG_HISTORY:
            try:
                records = json.loads(payload)
            except Exception:
                return
            events = []
            for r in records:
                e = Event(
                    timestamp=datetime.fromisoformat(r["ts"]),
                    kind="history",
                    peer_name=r["name"],
                    peer_ip=r["ip"],
                    text=r.get("text", ""),
                )
                events.append(e)
            with self.peers_lock:
                self.history = events + self.history
            for e in events:
                self.on_event(e)

    def _on_peer_disconnect(self, peer: Peer):
        with self.peers_lock:
            self.peers.pop(peer.ip, None)

        event = Event(
            timestamp=datetime.now(),
            kind="peer_disconnected",
            peer_name=peer.name,
            peer_ip=peer.ip,
        )
        with self.peers_lock:
            self.history.append(event)
        self.on_event(event)

    def broadcast_chat(self, text: str):
        with self.peers_lock:
            peers_snapshot = list(self.peers.values())

        for peer in peers_snapshot:
            peer.send_chat(text)

        event = Event(
            timestamp=datetime.now(),
            kind="chat_out",
            peer_name=self.own_name,
            peer_ip=self.own_ip,
            text=text,
        )
        with self.peers_lock:
            self.history.append(event)
        self.on_event(event)
