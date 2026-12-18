"""Работа с аккаунтом. Пока — оффлайн-режим, позже добавим Microsoft-вход."""
import uuid

# Стандартное пространство имён для детерминированных UUID
OFFLINE_NS = uuid.UUID("00000000-0000-0000-0000-000000000000")


def offline_uuid(username: str) -> str:
    """Один ник — один UUID, стабильно между запусками."""
    return str(uuid.uuid3(OFFLINE_NS, "OfflinePlayer:" + username))
