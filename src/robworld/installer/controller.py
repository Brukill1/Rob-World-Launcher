"""Логика установки: маркер, копирование exe, ярлыки."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from robworld import config
from robworld.core import paths
from robworld.core.paths import exe_dir, marker_path
from robworld.core.settings import Settings


def is_installed() -> bool:
    """Только маркер. Из исходников — установщик (лаунчер для отладки — отдельно)."""
    if not paths.is_frozen():
        # из исходников: лаунчер открываем так:
        # $env:ROBWORLD_DEV_LAUNCHER = "1"; python -m robworld
        return os.environ.get("ROBWORLD_DEV_LAUNCHER") == "1"
    if marker_path(exe_dir()).exists():
        return True
    saved = Settings().install_dir()
    if saved and marker_path(Path(saved)).exists():
        return True
    return False


def start_menu_dir() -> Path:
    base = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
    return Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def create_shortcuts(target_exe: Path) -> list[str]:
    """Ярлыки на рабочий стол и в меню Пуск. Возвращает список ошибок."""
    errors: list[str] = []
    try:
        import winshell
    except ImportError as e:
        return [f"winshell недоступен: {e}"]
    for dest in (Path(winshell.desktop()), start_menu_dir()):
        link = dest / "Rob World.lnk"
        try:
            with winshell.shortcut(str(link)) as sc:
                sc.path = str(target_exe)
                sc.working_directory = str(target_exe.parent)
                sc.description = config.APP_NAME
                sc.icon_location = str(target_exe)
        except Exception as e:  # noqa: BLE001
            errors.append(f"ярлык {link.name}: {e}")
    return errors


class InstallWorker(QThread):
    progress = pyqtSignal(int, int)   # скопировано, всего
    log = pyqtSignal(str)
    done = pyqtSignal(object)         # путь к установленному exe
    failed = pyqtSignal(str)

    def __init__(self, dest_dir: Path) -> None:
        super().__init__()
        self.dest_dir = dest_dir

    def run(self) -> None:
        try:
            if not paths.is_frozen():
                raise RuntimeError(
                    "Установка доступна только из собранного exe "
                    "(при запуске из исходников копировать нечего).")

            src = Path(paths.executable_path())
            self.dest_dir.mkdir(parents=True, exist_ok=True)
            target = self.dest_dir / config.LAUNCHER_EXE_NAME
            self.log.emit(f"Копирование в {self.dest_dir}…")

            total = src.stat().st_size
            copied = 0
            chunk = 512 * 1024
            with open(src, "rb") as fsrc, open(target, "wb") as fdst:
                while True:
                    buf = fsrc.read(chunk)
                    if not buf:
                        break
                    fdst.write(buf)
                    copied += len(buf)
                    self.progress.emit(copied, total)

            marker_path(self.dest_dir).write_text(
                f"installed={config.APP_VERSION}\n", encoding="utf-8")
            Settings().set_install_dir(str(self.dest_dir))

            self.log.emit("Создание ярлыков…")
            for err in create_shortcuts(target):
                self.log.emit(f"! {err}")

            self.log.emit("Установка завершена.")
            self.done.emit(target)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(f"{type(e).__name__}: {e}")


def run_installed(target_exe: Path) -> None:
    subprocess.Popen([str(target_exe)], cwd=str(target_exe.parent),
                     creationflags=subprocess.DETACHED_PROCESS)
    from PyQt6.QtWidgets import QApplication
    QApplication.instance().quit()
