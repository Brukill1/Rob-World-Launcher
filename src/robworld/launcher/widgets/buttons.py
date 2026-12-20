"""Переиспользуемые кнопки: серая карточная, ghost, пульсирующая."""
from __future__ import annotations

import math

from PyQt6.QtCore import QTimer, pyqtProperty
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QPushButton

from robworld import config


class MainButton(QPushButton):
    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName("MainButton")


class GhostButton(QPushButton):
    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName("GhostButton")


class PulseButton(QPushButton):
    """Кнопка с пульсирующей акцентной рамкой; интенсивность 0..1."""

    def __init__(self, text: str, object_name: str = "CardButton", parent=None) -> None:
        super().__init__(text, parent)
        self.setObjectName(object_name)
        self._glow = 0.0
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)

    @pyqtProperty(float)
    def glow(self) -> float:
        return self._glow

    def set_glow(self, v: float) -> None:
        self._glow = max(0.0, min(1.0, v))
        self.update()

    def _tick(self) -> None:
        self._phase += 0.09
        self.set_glow(0.5 + 0.5 * math.sin(self._phase))

    def set_pulsing(self, on: bool) -> None:
        if on and not self._timer.isActive():
            self._timer.start()
        elif not on and self._timer.isActive():
            self._timer.stop()
            self.set_glow(0.0)

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        if self._glow <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        alpha = int(50 + 185 * self._glow)
        p.setPen(QPen(QColor(255, 59, 78, alpha), 2))
        p.setBrush(QColor(0, 0, 0, 0))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -2, -2), 8, 8)
        p.end()
