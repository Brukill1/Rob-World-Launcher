"""Пути: exe, ресурсы пакета, маркер установки, папка игры."""
from __future__ import annotations

import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # Ресурсы в exe лежат как <_MEIPASS>/robworld/resources (см. datas в spec)
    PACKAGE_DIR = Path(getattr(sys, "_MEIPASS", ".")) / "robworld"
else:
    PACKAGE_DIR = Path(__file__).resolve().parent.parent

RESOURCE_DIR = PACKAGE_DIR / "resources"


def is_frozen() -> bool:
    """True, если код выполняется из собранного exe (PyInstaller)."""
    return bool(getattr(sys, "frozen", False))


def executable_path() -> Path:
    """Путь к исполняемому файлу (в exe) или к пакету (из исходников)."""
    if is_frozen():
        return Path(sys.executable).resolve()
    return PACKAGE_DIR


def exe_dir() -> Path:
    """Папка, где лежит исполняемый файл (в exe) или пакет (из исходников)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return PACKAGE_DIR


def marker_path(base_dir: Path) -> Path:
    """Файл-маркер установки в указанной папке."""
    return base_dir / ".robworld_installed"


def resource_path(relative: str) -> Path:
    """Абсолютный путь к ресурсу внутри пакета ('backgrounds/x.png' и т.п.)."""
    return RESOURCE_DIR / relative


def default_install_dir() -> Path:
    """Папка установки по умолчанию: %LOCALAPPDATA%\\RW Launcher."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "RW Launcher"


def install_dir() -> Path:
    """Папка, где установлен лаунчер.

    В exe это папка самого exe (RW Launcher), из исходников — пакет.
    """
    return exe_dir()


def game_dir() -> Path:
    """Папка игры Minecraft: %APPDATA%\\.minecraft (или переменная окружения)."""
    custom = os.environ.get("ROBWORLD_GAME_DIR")
    if custom:
        return Path(custom)
    base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(base) / ".minecraft"
