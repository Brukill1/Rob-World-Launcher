"""Опрос статуса Minecraft-сервера (Server List Ping) в отдельном потоке."""
from __future__ import annotations

import json
import socket
import struct
import time

from PyQt6.QtCore import QThread, pyqtSignal


def _read_varint(sock) -> int:
    num = 0
    for i in range(5):
        byte = sock.recv(1)
        if not byte:
            raise ConnectionError("connection closed")
        b = byte[0]
        num |= (b & 0x7F) << (7 * i)
        if not b & 0x80:
            break
    return num


def _pack_varint(value: int) -> bytes:
    out = b""
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out += bytes((b | 0x80,))
        else:
            out += bytes((b,))
            return out


def ping(host: str, port: int, timeout: float = 5.0) -> dict | None:
    """Server List Ping. Возвращает json-статус или None при недоступности."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            host_bytes = host.encode("utf-8")
            handshake = (b"\x00" + _pack_varint(-1)
                         + _pack_varint(len(host_bytes)) + host_bytes
                         + struct.pack(">H", port) + _pack_varint(1))
            sock.sendall(_pack_varint(len(handshake)) + handshake)
            request = b"\x00"
            sock.sendall(_pack_varint(len(request)) + request)

            length = _read_varint(sock)
            data = b""
            while len(data) < length:
                chunk = sock.recv(min(4096, length - len(data)))
                if not chunk:
                    break
                data += chunk
            # packet id 0x00 + длина строки + json
            idx = 1
            slen = 0
            shift = 0
            while True:
                b = data[idx]
                idx += 1
                slen |= (b & 0x7F) << shift
                shift += 7
                if not b & 0x80:
                    break
            return json.loads(data[idx:idx + slen].decode("utf-8", "replace"))
    except (OSError, ValueError, IndexError):
        return None


class StatusPoller(QThread):
    status_ready = pyqtSignal(bool, int, int)  # online, players, max

    def __init__(self, host: str, port: int, interval: float = 30.0) -> None:
        super().__init__()
        self.host = host
        self.port = port
        self.interval = interval
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        while not self._stop:
            info = ping(self.host, self.port)
            if info and "players" in info:
                players = int(info["players"].get("online", 0))
                max_players = int(info["players"].get("max", 0))
                self.status_ready.emit(True, players, max_players)
            else:
                self.status_ready.emit(False, 0, 0)
            # сон с возможностью быстрой остановки
            waited = 0.0
            while waited < self.interval and not self._stop:
                time.sleep(0.25)
                waited += 0.25
