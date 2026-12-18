"""Скачивание и применение обновления лаунчера."""
import os
import subprocess
import sys
import tempfile
import urllib.request


def download(new_url: str, install_dir: str, on_progress=None) -> str:
    """Скачивает новый exe в папку установки под временным именем."""
    dest = os.path.join(install_dir, "RobWorld_update.exe")
    request = urllib.request.Request(new_url, headers={"User-Agent": "RobWorldLauncher"})
    copied = 0
    with urllib.request.urlopen(request) as response, open(dest, "wb") as file:
        total = max(int(response.headers.get("Content-Length", 0)), 1)
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            file.write(chunk)
            copied += len(chunk)
            if on_progress:
                on_progress(copied, total)
    return dest


def apply_and_restart(downloaded_path: str) -> None:
    """Подменяет текущий exe скачанным и перезапускает лаунчер."""
    exe_name = os.path.basename(sys.executable)
    target = os.path.join(os.path.dirname(downloaded_path), exe_name)
    bat = os.path.join(tempfile.gettempdir(), "robworld_update.bat")
    with open(bat, "w", encoding="utf-8") as file:
        file.write('@echo off\r\n')
        file.write('timeout /t 2 /nobreak >nul\r\n')
        file.write(f'taskkill /f /im "{exe_name}" >nul 2>&1\r\n')
        file.write(f'move /y "{downloaded_path}" "{target}"\r\n')
        file.write(f'start "" "{target}"\r\n')
        file.write('del "%~f0"\r\n')
    subprocess.Popen(
        ["cmd", "/c", bat],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
