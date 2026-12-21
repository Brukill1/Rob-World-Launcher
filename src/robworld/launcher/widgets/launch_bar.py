"""Полоса статуса запуска: этапы установки и запуска клиента."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QWidget

from robworld import config


class LaunchBar(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("LaunchBar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(12)

        self.label = QLabel("готово к запуску")
        self.label.setStyleSheet(f"color: {config.TEXT}; font-size: 12px;")
        lay.addWidget(self.label, 0)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setStyleSheet(
            f"QProgressBar {{ background: {config.BG_DARK};"
            f"border: none; border-radius: 3px; }}"
            f"QProgressBar::chunk {{ background: {config.ACCENT};"
            f"border-radius: 3px; }}")
        lay.addWidget(self.bar, 1)

        self.pct = QLabel("0%")
        self.pct.setStyleSheet(
            f"color: {config.TEXT_MUTE}; font-size: 11px; min-width: 32px;")
        self.pct.setAlignment(Qt.AlignmentFlag.AlignRight
                              | Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.pct, 0)

        self.setStyleSheet(
            f"QWidget#LaunchBar {{ background: {config.PURPLE_DARK};"
            f"border: 1px solid {config.PURPLE}; border-radius: 10px; }}")

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self.raise_()

    def start(self, text: str = "подготовка…") -> None:
        self._hide_timer.stop()
        self.bar.setValue(0)
        self.pct.setText("0%")
        self.label.setText(text)
        self.show()
        self.raise_()

    def progress(self, pct: int, text: str | None = None) -> None:
        pct = max(0, min(100, int(pct)))
        self.bar.setValue(pct)
        self.pct.setText(f"{pct}%")
        if text:
            self.label.setText(text)
        if pct >= 100:
            self.finish()

    def finish(self, text: str = "игра запущена") -> None:
        self.bar.setValue(100)
        self.pct.setText("100%")
        self.label.setText(text)
        self._hide_timer.start(4000)

    def fail(self, text: str) -> None:
        self.label.setText(text)
        self.pct.setText("")
        self._hide_timer.start(6000)
