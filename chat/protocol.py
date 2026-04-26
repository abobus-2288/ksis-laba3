import struct
import socket

MSG_CHAT = 1
MSG_NAME = 2
MSG_HISTORY = 3
MSG_HISTORY_REQ = 4


def pack_message(msg_type: int, payload: str) -> bytes:
    encoded = payload.encode("utf-8")
    return struct.pack(">BH", msg_type, len(encoded)) + encoded


def unpack_message(data: bytes) -> tuple[int, str]:
    msg_type, payload_len = struct.unpack(">BH", data[:3])
    payload = data[3:3 + payload_len].decode("utf-8")
    return msg_type, payload


def read_frame(sock: socket.socket) -> tuple[int, str]:
    header = b""
    while len(header) < 3:
        chunk = sock.recv(3 - len(header))
        if not chunk:
            raise ConnectionError("Connection closed")
        header += chunk

    msg_type, payload_len = struct.unpack(">BH", header)

    payload_bytes = b""
    while len(payload_bytes) < payload_len:
        chunk = sock.recv(payload_len - len(payload_bytes))
        if not chunk:
            raise ConnectionError("Connection closed")
        payload_bytes += chunk

    return msg_type, payload_bytes.decode("utf-8")
