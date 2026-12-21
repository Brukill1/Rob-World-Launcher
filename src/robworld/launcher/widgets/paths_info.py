# -*- coding: utf-8 -*-
"""Блок путей для страницы настроек: папка лаунчера и папка Minecraft.

Клик по строке копирует путь в буфер обмена."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QVBoxLayout


def _detect_launcher_dir() -> str:
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve().parent)
    try:
        from robworld.core import paths  # type: ignore

        for name in dir(paths):
            if "launcher" in name.lower():
                val = getattr(paths, name)
                if isinstance(val, (str, Path)):
                    return str(val)
        # функция-получатель вроде launcher_root()
        for name in dir(paths):
            if "launcher" in name.lower():
                obj = getattr(paths, name)
                if callable(obj):
                    val = obj()
                    if isinstance(val, (str, Path)):
                        return str(val)
    except Exception:  # noqa: BLE001 — модуля может не быть, это нормально
        pass
    return str(Path.cwd())


def _detect_minecraft_dir() -> str:
    try:
        from robworld.core import paths  # type: ignore

        for name in dir(paths):
            if "minecraft" in name.lower():
                val = getattr(paths, name)
                if isinstance(val, (str, Path)):
                    return str(val)
                if callable(val):
                    res = val()
                    if isinstance(res, (str, Path)):
                        return str(res)
    except Exception:  # noqa: BLE001
        pass
    appdata = os.environ.get("APPDATA")
    if appdata:
        return str(Path(appdata) / ".minecraft")
    return str(Path.home() / ".minecraft")


class PathsInfo(QFrame):
    """Две строки с путями; клик копирует путь в буфер обмена."""

    def __init__(self, launcher_dir: str | None = None,
                 minecraft_dir: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            "QFrame { background: rgba(255, 255, 255, 0.05); border-radius: 12px; }"
            " QLabel { border: none; }"
        )
        self._launcher = launcher_dir or _detect_launcher_dir()
        self._mc = minecraft_dir or _detect_minecraft_dir()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(6)

        header = QLabel("ПУТИ УСТАНОВКИ")
        header.setStyleSheet(
            "color: rgba(255, 255, 255, 0.45); font-size: 11px; font-weight: 700; letter-spacing: 1px;"
        )
        lay.addWidget(header)
        self._add_row(lay, "Папка лаунчера", self._launcher)
        self._add_row(lay, "Minecraft", self._mc)

    def _add_row(self, lay: QVBoxLayout, title: str, value: str) -> None:
        row = QHBoxLayout()
        name = QLabel(title)
        name.setStyleSheet("color: rgba(255, 255, 255, 0.6); font-size: 12px;")
        val = QLabel(value)
        val.setToolTip("Нажми, чтобы скопировать путь")
        val.setCursor(Qt.CursorShape.PointingHandCursor)
        val.setStyleSheet("color: #e8e8e8; font-size: 12px;")
        val.mousePressEvent = lambda _e: self._copy(val, value)  # type: ignore[assignment]
        row.addWidget(name)
        row.addWidget(val, 1)
        lay.addLayout(row)

    def _copy(self, label: QLabel, text: str) -> None:
        clip = QApplication.clipboard()
        if clip is None:
            return
        clip.setText(text)
        old = label.text()
        label.setText("Скопировано ✓")
        label.setStyleSheet("color: #7dd87d; font-size: 12px;")
        QTimer.singleShot(1400, lambda: (label.setText(old),
                                         label.setStyleSheet("color: #e8e8e8; font-size: 12px;")))
