"""Проверка update.json на GitHub и скачивание обновления."""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from robworld import config
from robworld.core.paths import exe_dir
from robworld.core import logging as core_log

UA = {"User-Agent": f"{config.APP_NAME}/{config.APP_VERSION}"}


def fetch_update_info(url: str | None = None) -> dict | None:
    try:
        req = urllib.request.Request(url or config.update_json_url(), headers=UA)
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError, OSError):
        return None


def is_newer(remote: str, local: str) -> bool:
    def parts(v: str) -> tuple:
        return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) or (0,)
    try:
        return parts(remote) > parts(local)
    except ValueError:
        return False


class UpdateChecker(QThread):
    available = pyqtSignal(str, str)   # версия, url
    up_to_date = pyqtSignal()
    error = pyqtSignal(str)

    def run(self) -> None:
        info = fetch_update_info()
        if info is None:
            self.error.emit("не удалось получить update.json")
            return
        remote = str(info.get("version", ""))
        url = str(info.get("url", ""))
        if remote and url and is_newer(remote, config.APP_VERSION):
            self.available.emit(remote, url)
        else:
            self.up_to_date.emit()


class UpdateDownloader(QThread):
    progress = pyqtSignal(int, int)
    done = pyqtSignal(str)             # путь к скачанному exe
    error = pyqtSignal(str)

    def __init__(self, url: str) -> None:
        super().__init__()
        self.url = url

    def run(self) -> None:
        try:
            dest = Path(tempfile.gettempdir()) / "RobWorld_update.exe"
            req = urllib.request.Request(self.url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                total = int(r.headers.get("Content-Length", 0) or 0)
                done = 0
                with open(dest, "wb") as f:
                    while True:
                        buf = r.read(1024 * 256)
                        if not buf:
                            break
                        f.write(buf)
                        done += len(buf)
                        if total:
                            self.progress.emit(done, total)
            self.done.emit(str(dest))
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))


def apply_update(new_exe_path: str) -> None:
    """Замена текущего exe через bat-скрипт и перезапуск."""
    here = exe_dir()
    current = Path(here) / (config.LAUNCHER_EXE_NAME
                            if Path(here, config.LAUNCHER_EXE_NAME).exists()
                            else os.path.basename(sys_executable()))
    script = Path(tempfile.gettempdir()) / "robworld_update.bat"
    script.write_text(
        f"@echo off\r\n"
        f"timeout /t 2 /nobreak >nul\r\n"
        f"move /y \"{new_exe_path}\" \"{current}\"\r\n"
        f"start \"\" \"{current}\"\r\n"
        f"del \"%~f0\"\r\n", encoding="cp866")
    core_log.append(f"update: применяю {new_exe_path} -> {current}")
    subprocess.Popen(["cmd", "/c", str(script)],
                     creationflags=subprocess.CREATE_NO_WINDOW)
    from PyQt6.QtWidgets import QApplication
    QApplication.instance().quit()


def sys_executable() -> str:
    import sys
    return sys.executable
