"""Главная страница: прогресс клиента и большая кнопка ИГРАТЬ."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

from robworld import config
from robworld.core.settings import Settings
from robworld.launcher.widgets import theme
from robworld.launcher.widgets.buttons import PulseButton


class ClientProgress(QWidget):
    """Строка состояния клиента: текст + прогресс-бар установки."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.label = QLabel("Клиент готов к запуску")
        self.label.setStyleSheet(f"color: {theme.DIM}; font-size: 12px;"
                                 f"letter-spacing: 0.5px;")
        lay.addWidget(self.label)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(100)
        self.bar.setFixedHeight(6)
        self.bar.setTextVisible(False)
        lay.addWidget(self.bar)

    def set_progress(self, value: int, text: str) -> None:
        self.label.setText(text)
        self.bar.setValue(max(0, min(100, value)))

    def set_ready(self) -> None:
        self.label.setText("Клиент готов к запуску")
        self.bar.setValue(100)


class HomePage(QWidget):
    play_requested = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.settings = Settings()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(40, 28, 40, 34)
        lay.setSpacing(12)

        self.nick = QLabel(f"Игрок: {self.settings.nickname()}"
                           "  \u2022  меняется в Настройках лаунчера")
        self.nick.setStyleSheet(f"color: {theme.MUTE}; font-size: 11px;"
                                f"margin-left: 2px;")
        lay.addWidget(self.nick, 0, Qt.AlignmentFlag.AlignLeft)

        lay.addStretch(1)

        # нижний блок: статус установки + большая кнопка
        bottom = QVBoxLayout()
        bottom.setSpacing(16)
        self.progress = ClientProgress()
        self.progress.setFixedWidth(430)
        bottom.addWidget(self.progress, 0, Qt.AlignmentFlag.AlignLeft)

        self.play_btn = PulseButton("ИГРАТЬ")
        self.play_btn.setFixedSize(430, 58)
        self.play_btn.setStyleSheet(
            f"QPushButton {{ background: {config.ACCENT}; color: #ffffff;"
            f"border: none; border-radius: 12px; font-size: 16px;"
            f"font-weight: 800; letter-spacing: 4px; }}"
            f"QPushButton:hover {{ background: {config.ACCENT_DARK}; }}")
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.clicked.connect(self.play_requested)
        bottom.addWidget(self.play_btn, 0, Qt.AlignmentFlag.AlignLeft)

        lay.addLayout(bottom)

    def set_progress(self, value: int, text: str) -> None:
        self.progress.set_progress(value, text)

    def set_ready(self) -> None:
        self.progress.set_ready()

    def refresh_nickname(self) -> None:
        self.nick.setText(f"Игрок: {self.settings.nickname()}"
                          "  \u2022  меняется в Настройках лаунчера")
