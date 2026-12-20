"""Сайдбар: логотип-картинка на прозрачном фоне, 4 вкладки с иконками."""
from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from robworld import config
from robworld.core.paths import resource_path
from robworld.core.settings import Settings
from . import theme

NAV_ITEMS = (
    ("home", "Играть"),
    ("news", "Новости"),
    ("social", "Соц.сети"),
    ("settings", "Настройки"),
)

NICK_HINT = "Изменить ник можно в Настройках лаунчера"


class NavButton(QPushButton):
    """Вкладка: слева нарисованная иконка, справа текст; активная светится красным."""

    def __init__(self, key: str, label: str, parent=None) -> None:
        super().__init__(label, parent)
        self.key = key
        self.setCheckable(True)
        self.setFixedHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; text-align: left;
                padding-left: 48px; font-size: 13px; font-weight: 600;
                color: {theme.DIM}; border-radius: 8px;
            }}
            QPushButton:hover {{ color: {theme.TEXT}; background: rgba(255,255,255,0.04); }}
            QPushButton:checked {{ color: {theme.TEXT}; background: rgba(255,59,78,0.09); }}
        """)

    def _draw_icon(self, p: QPainter, key: str, color: QColor) -> None:
        cx, cy = 26.0, self.height() / 2.0
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color, 1.7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        if key == "home":  # треугольник плей
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            tri = QPolygonF([QPointF(cx - 4.5, cy - 7.0),
                             QPointF(cx - 4.5, cy + 7.0),
                             QPointF(cx + 7.5, cy)])
            p.drawPolygon(tri)

        elif key == "news":  # лист со строками
            p.drawRoundedRect(QRectF(cx - 8, cy - 8.5, 16, 17), 3, 3)
            for y in (cy - 3.5, cy + 0.5):
                p.drawLine(QPointF(cx - 4.5, y), QPointF(cx + 4.5, y))
            p.drawLine(QPointF(cx - 4.5, cy + 4.5), QPointF(cx + 1.5, cy + 4.5))

        elif key == "social":  # звезда
            pts = []
            for i in range(10):
                ang = -math.pi / 2 + i * math.pi / 5
                r = 9.0 if i % 2 == 0 else 3.8
                pts.append(QPointF(cx + r * math.cos(ang), cy + r * math.sin(ang)))
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPolygon(QPolygonF(pts))

        elif key == "settings":  # шестерёнка
            p.drawEllipse(QRectF(cx - 4.5, cy - 4.5, 9, 9))
            p.drawEllipse(QRectF(cx - 1.6, cy - 1.6, 3.2, 3.2))
            for i in range(8):
                ang = i * math.pi / 4
                x1 = cx + 6.0 * math.cos(ang)
                y1 = cy + 6.0 * math.sin(ang)
                x2 = cx + 8.6 * math.cos(ang)
                y2 = cy + 8.6 * math.sin(ang)
                p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def _icon_color(self) -> QColor:
        if self.isChecked() or self.underMouse():
            return QColor(theme.TEXT)
        return QColor(theme.DIM)

    def paintEvent(self, e) -> None:  # noqa: N802
        super().paintEvent(e)
        if self.isChecked():
            p = QPainter(self)
            grad = QLinearGradient(0, 0, 16, 0)
            grad.setColorAt(0.0, QColor(255, 59, 78, 185))
            grad.setColorAt(1.0, QColor(255, 59, 78, 0))
            p.fillRect(0, 0, 16, self.height(), grad)
            p.end()
        p = QPainter(self)
        self._draw_icon(p, self.key, self._icon_color())
        p.end()


class Sidebar(QFrame):
    navigate = pyqtSignal(str)
    support_requested = pyqtSignal()

    WIDTH = 230

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(self.WIDTH)
        self._settings = Settings()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 24, 0, 18)
        root.setSpacing(4)

        # логотип на прозрачном фоне, без подписи
        logo = QLabel()
        pix = QPixmap(str(resource_path("icons/logo.png")))
        if not pix.isNull():
            logo.setPixmap(pix.scaledToHeight(56,
                            Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText(
                f'<span style="color:{theme.TEXT};font-weight:800;">Rob</span>'
                f'<span style="color:{config.ACCENT};font-weight:800;">World!</span>')
            logo.setStyleSheet("font-size: 22px;")
        logo.setStyleSheet(logo.styleSheet() + "margin-left: 20px;")
        root.addWidget(logo)

        root.addSpacing(22)

        self._nav: dict[str, NavButton] = {}
        for key, label in NAV_ITEMS:
            btn = NavButton(key, label)
            btn.clicked.connect(lambda _=False, k=key: self.navigate.emit(k))
            self._nav[key] = btn
            root.addWidget(btn)
        self._nav["home"].setChecked(True)

        root.addStretch(1)
        root.addStretch(1)

        # кнопка по центру
        support = QPushButton("Тех. Поддержка")
        support.setObjectName("GhostButton")
        support.setCursor(Qt.CursorShape.PointingHandCursor)
        support.setFixedWidth(180)
        support.clicked.connect(self.support_requested)
        root.addWidget(support, 0, Qt.AlignmentFlag.AlignHCenter)

        acc_row = QHBoxLayout()
        acc_row.setContentsMargins(22, 12, 0, 0)
        self.avatar = QLabel()
        self.avatar.setFixedSize(34, 34)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar.setToolTip(NICK_HINT)
        acc_row.addWidget(self.avatar)
        self.nick = QLabel(self._settings.nickname())
        self.nick.setStyleSheet(f"color: {theme.DIM}; font-size: 12px; margin-left: 8px;")
        self.nick.setToolTip(NICK_HINT)
        acc_row.addWidget(self.nick)
        acc_row.addStretch(1)
        root.addLayout(acc_row)
        self.refresh_account()

    def paintEvent(self, e) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme.SIDEBAR_BG))
        p.setPen(QColor(255, 255, 255, 10))
        p.drawLine(self.width() - 1, 0, self.width() - 1, self.height())
        p.end()

    def _style_avatar(self) -> None:
        self.avatar.setStyleSheet(
            f"background: {theme.BTN_GREY}; border-radius: 17px;"
            f"color: {config.ACCENT}; font-weight: 800; font-size: 15px;")

    def set_active(self, key: str) -> None:
        for k, b in self._nav.items():
            b.setChecked(k == key)

    def refresh_account(self) -> None:
        nick = self._settings.nickname()
        self.nick.setText(nick)
        self.avatar.setText(nick[0].upper() if nick else "?")
        self._style_avatar()
