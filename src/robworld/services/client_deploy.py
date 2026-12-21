"""Развёртывание клиента robworld: проверка, загрузка jar, установка в mods."""
from __future__ import annotations

import os
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from robworld import config

CLIENT_VERSION = "1.0.0"
CLIENT_JAR_NAME = f"robworld-client-{CLIENT_VERSION}.jar"


def _clients_root() -> Path:
    """Отдельная папка для клиентов (не внутри лаунчера)."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "RobWorld" / "clients"


def client_dir() -> Path:
    """Папка клиента — она же папка игры для Fabric-профиля и запуска."""
    return _clients_root() / f"robworld-client-{CLIENT_VERSION}"


def mods_dir() -> Path:
    return client_dir() / "mods"


def installed_jar() -> Path:
    return mods_dir() / CLIENT_JAR_NAME


def marker_path() -> Path:
    return client_dir() / f".{CLIENT_VERSION}.installed"


def is_installed() -> bool:
    """Клиент установлен, если jar на месте и стоит маркер версии."""
    return installed_jar().exists() and marker_path().exists()


def client_url() -> str:
    """Ссылка на jar клиента из релиза (задаётся в config.CLIENT_URL)."""
    return getattr(config, "CLIENT_URL", "")


class ClientDeployWorker(QThread):
    """Качает jar клиента в отдельном потоке."""
    progress = pyqtSignal(int, str)   # процент, текст
    status = pyqtSignal(str)
    done = pyqtSignal(str)            # путь к установленному jar
    failed = pyqtSignal(str)

    def run(self) -> None:
        url = client_url()
        if not url:
            self.failed.emit("Не задан адрес загрузки клиента (config.CLIENT_URL).")
            return
        try:
            self.status.emit(f"загрузка {CLIENT_JAR_NAME}…")
            self.progress.emit(0, f"загрузка {CLIENT_JAR_NAME}…")
            dest = installed_jar()
            dest.parent.mkdir(parents=True, exist_ok=True)
            self._download(url, dest)
            marker_path().write_text(CLIENT_VERSION, encoding="utf-8")
            self.progress.emit(100, "клиент готов")
            self.done.emit(str(dest))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))

    def _download(self, url: str, dest: Path) -> None:
        req = urllib.request.Request(
            url, headers={"User-Agent": f"{config.APP_NAME}/{config.APP_VERSION}"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            received = 0
            with open(dest, "wb") as f:
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    received += len(chunk)
                    if total:
                        pct = min(100, int(received * 100 / total))
                        self.progress.emit(pct,
                                           f"загрузка {CLIENT_JAR_NAME}… {pct}%")
        if dest.stat().st_size == 0:
            raise RuntimeError("Скачанный файл пуст — проверьте ссылку CLIENT_URL.")
