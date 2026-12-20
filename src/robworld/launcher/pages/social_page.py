"""Страница «Соц.сети»: карточки-ссылки из config.SOCIAL_LINKS."""
from __future__ import annotations

import webbrowser

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton,
                             QVBoxLayout, QWidget)

from robworld import config
from robworld.launcher.widgets import theme


class LinkCard(QFrame):
    def __init__(self, name: str, url: str) -> None:
        super().__init__()
        self._url = url
        self.setObjectName("LinkCard")
        self.setFixedHeight(58)
        self.setFixedWidth(460)
        self.setStyleSheet(f"""
            QFrame#LinkCard {{
                background: {theme.CARD_BG};
                border: 1px solid rgba(255,255,255,0.05);
                border-radius: 10px;
            }}
            QFrame#LinkCard:hover {{ background: {theme.CARD_HOVER}; }}
        """)
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 0, 12, 0)
        title = QLabel(name)
        title.setStyleSheet(f"color: {theme.TEXT}; font-size: 14px; font-weight: 700;")
        row.addWidget(title)
        row.addStretch(1)
        btn = QPushButton("ОТКРЫТЬ")
        btn.setStyleSheet(
            f"background: {theme.BTN_GREY}; color: {theme.TEXT}; font-weight: 700;"
            f"border: none; border-radius: 8px; padding: 8px 18px; font-size: 11px;"
            f"letter-spacing: 1px;")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(self._open)
        row.addWidget(btn)

    def _open(self) -> None:
        webbrowser.open(self._url)


class SocialPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 26, 36, 28)
        lay.setSpacing(14)

        title = QLabel("СОЦ.СЕТИ")
        title.setStyleSheet(f"color: {theme.TEXT}; font-size: 26px;"
                            f"font-weight: 800; letter-spacing: 4px;")
        lay.addWidget(title)

        sub = QLabel("Наше сообщество, новости и помощь — везде под одним именем.")
        sub.setStyleSheet(f"color: {theme.MUTE}; font-size: 12px;")
        lay.addWidget(sub)
        lay.addSpacing(8)

        for name, url in config.SOCIAL_LINKS.items():
            lay.addWidget(LinkCard(name, url), 0, Qt.AlignmentFlag.AlignLeft)

        lay.addStretch(1)
