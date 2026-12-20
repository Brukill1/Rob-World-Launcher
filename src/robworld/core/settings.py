"""Типизированная обёртка над QSettings("RobWorld", "Launcher")."""
from __future__ import annotations

from PyQt6.QtCore import QSettings

from robworld import config
from robworld.core.paths import default_install_dir


class Settings:
    def __init__(self) -> None:
        self._q = QSettings(config.ORG_NAME, "Launcher")

    # --- generic -------------------------------------------------------
    def get_raw(self, key: str, default=None):
        v = self._q.value(key, default)
        return default if v in (None, "") else v

    def set_raw(self, key: str, value) -> None:
        self._q.setValue(key, value)
        self._q.sync()

    # --- типизированные -------------------------------------------------
    def ram_gb(self) -> int:
        return int(self.get_raw("ram_gb", 4))

    def set_ram_gb(self, v: int) -> None:
        self.set_raw("ram_gb", int(v))

    def game_dir(self) -> str:
        return str(self.get_raw("game_dir", "")) or ""

    def set_game_dir(self, v: str) -> None:
        self.set_raw("game_dir", v)

    def client_dir(self) -> str:
        return str(self.get_raw("client_dir", ""))

    def set_client_dir(self, v: str) -> None:
        self.set_raw("client_dir", v)

    def install_dir(self) -> str:
        return str(self.get_raw("install_dir", ""))

    def set_install_dir(self, v: str) -> None:
        self.set_raw("install_dir", v)

    def auto_update(self) -> bool:
        return str(self.get_raw("auto_update", True)).lower() in ("1", "true", "yes")

    def set_auto_update(self, v: bool) -> None:
        self.set_raw("auto_update", bool(v))

    def poll_minutes(self) -> int:
        return int(self.get_raw("poll_minutes", 15))

    def set_poll_minutes(self, v: int) -> None:
        self.set_raw("poll_minutes", int(v))

    def pulse_threshold(self) -> int:
        return int(self.get_raw("pulse_threshold", 0))

    def set_pulse_threshold(self, v: int) -> None:
        self.set_raw("pulse_threshold", int(v))

    def nickname(self) -> str:
        return str(self.get_raw("nickname", "Player")) or "Player"

    def set_nickname(self, v: str) -> None:
        self.set_raw("nickname", v)
