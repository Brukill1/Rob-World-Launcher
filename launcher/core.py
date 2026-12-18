"""Ядро лаунчера: установка версии, сборка команды запуска, запуск процесса.
Не знает про PyQt — только факты про Minecraft."""
import os
import re
import shutil
import subprocess

import minecraft_launcher_lib

from .account import offline_uuid

GAME_VERSION = "1.21.11"
REQUIRED_JAVA_MAJOR = 21

def game_dir() -> str:
    """Папка игры — своя у каждого пользователя Windows."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, ".robworld")


def is_installed() -> bool:
    json_path = os.path.join(game_dir(), "versions", GAME_VERSION, f"{GAME_VERSION}.json")
    return os.path.isfile(json_path)


def java_path() -> str | None:
    exe = "javaw.exe" if os.name == "nt" else "java"
    return shutil.which(exe) or shutil.which("java")


def java_major() -> int | None:
    """Возвращает старшую версию Java или None, если Java не найдена."""
    path = java_path()
    if not path:
        return None
    try:
        result = subprocess.run(
            [path, "-version"], capture_output=True, text=True, timeout=10
        )
    except Exception:
        return None
    match = re.search(r'version "?(?:1\.)?(\d+)', result.stderr + result.stdout)
    return int(match.group(1)) if match else None


def install_version(callback: dict) -> None:
    """Скачивает версию и всё недостающее. Повторный вызов — докачка."""
    minecraft_launcher_lib.install.install_minecraft_version(
        GAME_VERSION, game_dir(), callback=callback
    )


def build_command(
    username: str,
    ram_gb: int,
    server: str,
    executable: str | None = None,
) -> list[str]:
    """Собирает полную команду запуска Java для версии GAME_VERSION."""
    options = {
        "username": username,
        "uuid": offline_uuid(username),
        "token": "",  # для оффлайн-сервера (online-mode=false) не нужен
        "jvmArguments": [
            f"-Xmx{ram_gb}G",
            f"-Xms{max(1, ram_gb // 2)}G",
            "-XX:+UseG1GC",
        ],
    }
    if executable:
        options["executablePath"] = executable  # полный путь до javaw/java
    if server:
        host, _, port = server.partition(":")
        options["server"] = host
        options["port"] = port if port else "25565"  # библиотека ждёт строку
    return minecraft_launcher_lib.command.get_minecraft_command(
        GAME_VERSION, game_dir(), options
    )


def run_game(cmd: list[str], cwd: str) -> int:
    """Блокирующе запускает игру и возвращает код возврата процесса."""
    return subprocess.run(cmd, cwd=cwd).returncode
