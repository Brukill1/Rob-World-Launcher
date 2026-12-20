"""Аккаунт игрока: никнейм и оффлайн-UUID."""
from __future__ import annotations

import hashlib
import uuid

from robworld.core.settings import Settings


def offline_uuid(nickname: str) -> str:
    """UUID по образцу OfflinePlayer из Minecraft: md5 от 'OfflinePlayer:<ник>'."""
    data = hashlib.md5(("OfflinePlayer:" + nickname).encode("utf-8")).digest()
    b = bytearray(data)
    b[6] = (b[6] & 0x0F) | 0x30  # version 3
    b[8] = (b[8] & 0x3F) | 0x80  # variant IETF
    return str(uuid.UUID(bytes=bytes(b)))


def ensure_account(settings: Settings | None = None) -> tuple[str, str]:
    s = settings or Settings()
    nick = s.nickname()
    return nick, offline_uuid(nick)
