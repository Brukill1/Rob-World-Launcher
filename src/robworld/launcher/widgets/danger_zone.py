# -*- coding: utf-8 -*-
"""Опасная зона в настройках: кнопка полного удаления лаунчера."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QFrame, QLabel, QMessageBox, QPushButton, QVBoxLayout

_DELETE_FLAG = "CREATE_NO_WINDOW"


class DangerZone(QFrame):
    """Красная панель с кнопкой удаления лаунчера и двойным подтверждением."""

    def __init__(self, launcher_dir: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            "QFrame { background: rgba(51, 0, 0, 0.55); border: 1px solid rgba(255, 77, 77, 0.35);"
            " border-radius: 12px; }"
            " QLabel { border: none; }"
        )
        self._launcher_dir = Path(launcher_dir) if launcher_dir else None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(6)

        warn = QLabel("⚠ ОПАСНОЕ ДЕЙСТВИЕ")
        warn.setStyleSheet("color: #ff4d4d; font-weight: 800; font-size: 13px; border: none;")
        desc = QLabel("Кнопка ниже полностью удалит лаунчер и все его файлы с этого компьютера.")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #aaaaaa; font-size: 11px; border: none;")

        self._btn = QPushButton("УДАЛИТЬ ЛАУНЧЕР")
        self._btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn.setFixedHeight(44)
        self._btn.setStyleSheet(
            "QPushButton { background: #4d0000; color: #ff4d4d; border: 1px solid #7a1a1a;"
            " border-radius: 8px; font-weight: 700; font-size: 14px; }"
            "QPushButton:hover { background: #6b0000; }"
            "QPushButton:pressed { background: #330000; }"
        )
        self._btn.clicked.connect(self._on_uninstall)

        lay.addWidget(warn)
        lay.addWidget(desc)
        lay.addSpacing(6)
        lay.addWidget(self._btn)

    # --- подтверждения ---
    def _on_uninstall(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("Удаление лаунчера")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText("Удалить лаунчер полностью?")
        box.setInformativeText(
            "Все файлы лаунчера в его папке будут безвозвратно удалены.\n"
            "Minecraft и установленный клиент не затрагиваются."
        )
        yes = box.addButton("Удалить", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not yes:
            return

        box2 = QMessageBox(self)
        box2.setWindowTitle("Подтверждение")
        box2.setIcon(QMessageBox.Icon.Critical)
        box2.setText("Вы уверены? Это действие нельзя отменить.")
        yes2 = box2.addButton("Да, удалить безвозвратно", QMessageBox.ButtonRole.DestructiveRole)
        box2.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
        box2.exec()
        if box2.clickedButton() is not yes2:
            return

        self._do_uninstall()

    # --- само удаление ---
    def _launcher_root(self) -> Path:
        if self._launcher_dir:
            return self._launcher_dir
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve().parent
        return Path.cwd()

    def _do_uninstall(self) -> None:
        root = self._launcher_root()
        try:
            if getattr(sys, "frozen", False):
                exe = Path(sys.executable).resolve()
                staging = root / f"__rw_uninstall_{os.getpid()}.exe"
                os.rename(exe, staging)  # работающий exe нельзя удалить напрямую — переименовываем
                for child in root.iterdir():
                    if child == staging:
                        continue
                    if child.is_dir():
                        shutil.rmtree(child, ignore_errors=True)
                    else:
                        try:
                            child.unlink()
                        except OSError:
                            pass
                bat = Path(os.environ.get("TEMP", root)) / f"rw_uninstall_{os.getpid()}.bat"
                bat.write_text(
                    "@echo off\r\n"
                    "timeout /t 2 /nobreak >nul\r\n"
                    f'del /f /q "{staging}"\r\n'
                    f'rmdir /q "{root}"\r\n'
                    f'del /f /q "{bat}"\r\n',
                    encoding="utf-8",
                )
                flags = 0
                if sys.platform == "win32":
                    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, _DELETE_FLAG, 0)
                subprocess.Popen(["cmd", "/c", str(bat)], creationflags=flags)
            else:
                # запуск из исходников: просто чистим папку сборки, если она есть
                for name in ("dist", "build"):
                    shutil.rmtree(root / name, ignore_errors=True)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить файлы:\n{exc}")
            return

        QMessageBox.information(self, "Готово", "Лаунчер удалён. Приложение закроется.")
        app = QApplication.instance()
        if app is not None:
            app.quit()
