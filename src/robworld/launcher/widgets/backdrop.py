"""Фон страниц: графит + арт справа с плавным затуханием влево."""
from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap

from robworld import config
from robworld.core.paths import resource_path
from . import theme


def right_rounded_path(w: float, h: float, r: float) -> QPainterPath:
    """Скругление только справа (слева стык с сайдбаром)."""
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), r, r)
    path.addRect(QRectF(0, 0, r * 2, h))
    return path.simplified()


def paint_backdrop(widget, painter: QPainter, art: QPixmap | None = None) -> None:
    w, h = widget.width(), widget.height()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setClipPath(right_rounded_path(w, h, config.CORNER_RADIUS))
    painter.fillRect(widget.rect(), QColor(theme.BG))
    if art is not None and not art.isNull():
        scaled = art.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                            Qt.TransformationMode.SmoothTransformation)
        painter.drawPixmap(w - scaled.width(), h - scaled.height(), scaled)
        g = QLinearGradient(w * 0.38, 0, w * 0.78, 0)
        g.setColorAt(0.0, QColor(theme.BG))
        g.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(widget.rect(), g)
    painter.end()


def load_art(name: str) -> QPixmap:
    return QPixmap(str(resource_path(f"backgrounds/{name}")))
