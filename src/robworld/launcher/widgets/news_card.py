# -*- coding: utf-8 -*-
"""Карточка новости: заголовок сверху, картинка под ним, текст ниже."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout


class NewsCard(QFrame):
    """Заголовок -> картинка -> описание. Картинка масштабируется по ширине карточки."""

    def __init__(self, title: str, text: str, image_path: str | None = None,
                 parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            "QFrame { background: rgba(20, 20, 30, 0.85); border-radius: 16px; }"
            " QLabel { border: none; }"
        )
        self._pix: QPixmap | None = None
        self._img = QLabel()
        self._img.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)

        title_lbl = QLabel(title)
        title_lbl.setWordWrap(True)
        title_lbl.setStyleSheet("font-size: 17px; font-weight: 700; color: white;")
        lay.addWidget(title_lbl)

        if image_path and Path(image_path).exists():
            self._pix = QPixmap(str(image_path))
        if self._pix is not None and not self._pix.isNull():
            self._img.setMinimumHeight(120)
            lay.addWidget(self._img)  # добавляется ровно один раз
        else:
            self._pix = None
            self._img.hide()

        desc = QLabel(text)
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #cccccc; font-size: 13px;")
        lay.addWidget(desc)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self._pix is None or self._pix.isNull():
            return
        target_w = max(40, self.width() - 32)  # минус отступы карточки
        scaled = self._pix.scaledToWidth(
            target_w, Qt.TransformationMode.SmoothTransformation
        )
        max_h = 220
        if scaled.height() > max_h:
            scaled = self._pix.scaled(
                target_w, max_h,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
        self._img.setPixmap(scaled)
