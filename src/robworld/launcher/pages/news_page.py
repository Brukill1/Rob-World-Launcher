"""Страница новостей: заголовок + карточки (фото, заголовок, текст)."""
from __future__ import annotations

import json

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QLabel, QScrollArea, QVBoxLayout, QWidget,
                             QFrame, QSizePolicy)

from robworld import config
from robworld.core.paths import resource_path


class NewsCard(QFrame):
    def __init__(self, title: str, body: str, image_file: str | None, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)

        t = QLabel(title)
        t.setStyleSheet(f"color: {config.TEXT}; font-size: 16px; font-weight: 700;")
        t.setWordWrap(True)
        lay.addWidget(t)

        if image_file:
            path = resource_path(f"news/{image_file}")
            if path.exists():
                pic = QLabel()
                pix = QPixmap(str(path))
                if not pix.isNull():
                    pic.setPixmap(pix.scaledToWidth(560,
                                  Qt.TransformationMode.SmoothTransformation))
                    pic.setAlignment(Qt.AlignmentFlag.AlignHCenter)
                    lay.addWidget(pic)

        b = QLabel(body)
        b.setStyleSheet(f"color: {config.TEXT_DIM}; font-size: 13px;")
        b.setWordWrap(True)
        lay.addWidget(b)


class NewsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(48, 48, 48, 32)
        root.setSpacing(16)

        title = QLabel("НОВОСТИ")
        title.setStyleSheet(f"color: {config.TEXT}; font-size: 26px;"
                            f"font-weight: 800; letter-spacing: 4px;")
        root.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self.list_lay = QVBoxLayout(container)
        self.list_lay.setContentsMargins(0, 0, 12, 0)
        self.list_lay.setSpacing(14)
        self.list_lay.addStretch(1)
        scroll.setWidget(container)
        root.addWidget(scroll, 1)

        self.load_news()

    def load_news(self) -> None:
        data_file = resource_path("news/news.json")
        items = []
        if data_file.exists():
            try:
                items = json.loads(data_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                items = []
        if not items:
            items = [{"title": "Сервер открыт",
                      "body": "Добро пожаловать на Rob World! Пока новостей нет — "
                              "заполни resources/news/news.json."}]
        for item in items:
            card = NewsCard(item.get("title", ""), item.get("body", ""),
                            item.get("image"))
            self.list_lay.insertWidget(self.list_lay.count() - 1, card)
