"""Экран загрузки: логотип, прогресс, плавное исчезновение."""
from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import (QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                             QProgressBar, QVBoxLayout, QWidget)

from robworld import config
from robworld.core.paths import resource_path
from robworld.launcher.widgets import theme


class BootOverlay(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setGeometry(parent.rect())
        lay = QVBoxLayout(self)
        lay.addStretch(2)

        logo_path = resource_path("icons/logo.png")
        pix = QPixmap(str(logo_path))
        if not pix.isNull():
            self.logo = QLabel()
            self.logo.setPixmap(pix.scaledToHeight(96,
                                Qt.TransformationMode.SmoothTransformation))
            self.logo.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        else:
            self.logo = QLabel("ROB WORLD")
            self.logo.setStyleSheet(
                f"color: {theme.TEXT}; font-size: 32px; font-weight: 800;"
                f"letter-spacing: 8px;")
        self.logo.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(self.logo)

        self.subtitle = QLabel("подготовка клиента…")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.subtitle.setStyleSheet(f"color: {theme.DIM}; letter-spacing: 2px;"
                                    f"margin-top: 10px; font-size: 12px;")
        lay.addWidget(self.subtitle)

        wrap = QHBoxLayout()
        wrap.setContentsMargins(110, 22, 110, 0)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        wrap.addWidget(self.bar)
        lay.addLayout(wrap)
        lay.addStretch(3)

        self._anim: QPropertyAnimation | None = None

    def set_progress(self, value: int, text: str) -> None:
        self.bar.setValue(value)
        self.subtitle.setText(text)

    def start(self) -> None:
        self.show()
        self.raise_()

    def finish(self) -> None:
        self.set_progress(100, "готово")
        effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(effect)
        self._anim = QPropertyAnimation(effect, b"opacity", self)
        self._anim.setDuration(400)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._anim.finished.connect(self.hide)
        self._anim.start()

    def paintEvent(self, e) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme.BG))
        p.end()
