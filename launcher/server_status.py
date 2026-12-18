"""Получение статуса Minecraft-сервера (Server List Ping, протокол 1.7+)."""
import json
import socket
import struct


def _pack_varint(value: int) -> bytes:
    out = b""
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out += bytes([byte | 0x80])
        else:
            out += bytes([byte])
            return out


def _read_varint(sock) -> int:
    number = 0
    for i in range(5):
        chunk = sock.recv(1)
        if not chunk:
            raise ConnectionError("Соединение закрыто")
        byte = chunk[0]
        number |= (byte & 0x7F) << (7 * i)
        if not byte & 0x80:
            return number
    raise ConnectionError("Слишком длинный varint")


def _read_exact(sock, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Соединение закрыто")
        data += chunk
    return data


def fetch_status(host: str, port: int, timeout: float = 4.0) -> dict:
    """Возвращает {"online": int, "max": int, "motd": str} или бросает исключение."""
    with socket.create_connection((host, port), timeout=timeout) as sock:
        host_bytes = host.encode()
        handshake = (_pack_varint(0x00) + _pack_varint(767)
                     + _pack_varint(len(host_bytes)) + host_bytes
                     + struct.pack(">H", port) + _pack_varint(1))
        sock.sendall(_pack_varint(len(handshake)) + handshake)

        request = _pack_varint(0x00)
        sock.sendall(_pack_varint(len(request)) + request)

        _read_varint(sock)   # длина пакета — пропускаем
        _read_varint(sock)   # id пакета (0x00)
        str_len = _read_varint(sock)
        payload = json.loads(_read_exact(sock, str_len).decode("utf-8"))

    players = payload.get("players", {})
    motd = payload.get("description", {})
    if isinstance(motd, dict):
        motd = motd.get("text", "")
    return {
        "online": int(players.get("online", 0)),
        "max": int(players.get("max", 0)),
        "motd": str(motd).strip(),
    }
