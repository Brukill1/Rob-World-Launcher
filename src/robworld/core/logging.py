"""Журнал и окно критических ошибок (crash.log рядом с exe)."""
from __future__ import annotations

import datetime
import sys
import traceback
import webbrowser
from pathlib import Path

from robworld import config
from robworld.core.paths import exe_dir

LOG_NAME = "crash.log"


def log_file() -> Path:
    try:
        return exe_dir() / LOG_NAME
    except Exception:
        return Path.home() / LOG_NAME


def append(line: str) -> None:
    try:
        with open(log_file(), "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {line}\n")
    except OSError:
        pass


def log_crash(text: str, header: str = "UNCAUGHT EXCEPTION") -> None:
    append("=" * 60)
    append(header)
    append(text.strip())
    append("=" * 60)


def error_dialog(report: str) -> None:
    """Окно ошибки: копия отчёта в буфер + Discord, либо закрыть."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    import ctypes

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    box = QMessageBox()
    box.setWindowTitle(f"{config.APP_NAME} — ошибка")
    box.setIcon(QMessageBox.Icon.Critical)
    box.setText("Произошла непредвиденная ошибка.")
    box.setDetailedText(report)
    contact = box.addButton("Связаться с разработчиком",
                            QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Закрыть", QMessageBox.ButtonRole.RejectRole)
    box.exec()
    if box.clickedButton() is contact:
        try:
            ctypes.windll.user32.OpenClipboard(0)
            ctypes.windll.user32.EmptyClipboard()
            ctypes.windll.user32.SetClipboardData(1, None)
        except Exception:
            pass
        QApplication.clipboard().setText(report)
        webbrowser.open(config.DISCORD_URL)


def install_excepthook() -> None:
    def hook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        log_crash(text)
        print(text, file=sys.stderr)
        try:
            error_dialog(text)
        except Exception:
            pass
    sys.excepthook = hook


def report_header() -> str:
    return f"{config.APP_NAME} {config.APP_VERSION} | Python {sys.version.split()[0]}"
