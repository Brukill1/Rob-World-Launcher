"""Диалог обновления: стеклянная карточка, акцент, прогресс, changelog."""
from __future__ import annotations

import math

from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPlainTextEdit,
                             QProgressBar, QPushButton, QVBoxLayout)

ACCENT = QColor(255, 59, 78)
TEXT_MAIN = QColor(240, 240, 245)
TEXT_DIM = QColor(160, 158, 170)


class GlowButton(QPushButton):
    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(52)
        self._hover = False
        self.setStyleSheet(
            "QPushButton { background: transparent; border: none; color: white;"
            "font-size: 14px; font-weight: 800; letter-spacing: 3px; }"
            "QPushButton:disabled { color: rgba(255,255,255,0.55); }")

    def enterEvent(self, e) -> None:  # noqa: N802
        self._hover = True
        self.update()

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._hover = False
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self._hover and self.isEnabled():
            halo = QRectF(rect).adjusted(-6, -6, 6, 6)
            glow = QLinearGradient(0, 0, 0, self.height())
            glow.setColorAt(0.0, QColor(255, 80, 96, 190))
            glow.setColorAt(1.0, QColor(255, 59, 78, 190))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawRoundedRect(halo, 16, 16)
            p.setBrush(QColor(255, 80, 96))
        elif self.isEnabled():
            grad = QLinearGradient(0, 0, 0, self.height())
            grad.setColorAt(0.0, ACCENT)
            grad.setColorAt(1.0, QColor(219, 40, 58))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 26))
        p.drawRoundedRect(rect, 12, 12)
        p.end()
        super().paintEvent(event)


class UpdateDialog(QDialog):
    """Окно «доступна новая версия»: changelog, прогресс, свечение, пульс."""

    def __init__(self, version: str, url: str, notes: str = "",
                 parent=None) -> None:
        super().__init__(parent)
        self._url = url
        self.setWindowTitle("Обновление Rob World")
        self.setFixedSize(460, 440)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 26, 26, 22)

        title = QLabel(f'<span style="color:{TEXT_MAIN.name()};">Rob</span>'
                       f'<span style="color:{ACCENT.name()};">World</span>'
                       f'<span style="color:{TEXT_DIM.name()}; font-size:16px;">'
                       f' · обновление {version}</span>')
        title.setStyleSheet("font-size: 24px; font-weight: 800;")
        root.addWidget(title)

        head = QLabel("ЧТО НОВОГО")
        head.setStyleSheet(f"color: {TEXT_DIM.name()}; font-size: 11px;"
                           "letter-spacing: 2px; margin-top: 8px;")
        root.addWidget(head)

        self.notes = QPlainTextEdit(notes or "—")
        self.notes.setReadOnly(True)
        self.notes.setStyleSheet(
            "QPlainTextEdit { background: rgba(0,0,0,0.35); color: white;"
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 12px;"
            "padding: 10px; font-size: 13px; }")
        root.addWidget(self.notes, 1)

        self.progress = QProgressBar()
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(
            "QProgressBar { border-radius: 3px; background: rgba(255,255,255,0.10); }"
            f"QProgressBar::chunk {{ border-radius: 3px; background: {ACCENT.name()}; }}")
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        self.status = QLabel("Нажмите «Обновить», чтобы установить новую версию.")
        self.status.setStyleSheet(f"color: {TEXT_DIM.name()}; font-size: 12px;")
        root.addWidget(self.status)

        row = QHBoxLayout()
        later = QPushButton("ПОЗЖЕ")
        later.setCursor(Qt.CursorShape.PointingHandCursor)
        later.setFixedSize(120, 52)
        later.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.10); color: white;"
            "border-radius: 12px; font-weight: 700; font-size: 12px;"
            "letter-spacing: 1px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.20); }")
        later.clicked.connect(self.reject)
        self.btn = GlowButton("ОБНОВИТЬ")
        self.btn.clicked.connect(self._start)
        row.addWidget(later)
        row.addWidget(self.btn, 1)
        root.addLayout(row)

        # пульсация обводки
        self._ticks = 0
        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(40)
        self._pulse_timer.timeout.connect(self._tick)

    def _tick(self) -> None:
        self._ticks += 1
        self._phase = (math.sin(self._ticks * 0.08) + 1) / 2
        self.update()

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self._pulse_timer.start()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 18, 18)

        glass = QLinearGradient(0, 0, 0, self.height())
        glass.setColorAt(0.0, QColor(24, 20, 30, 240))
        glass.setColorAt(1.0, QColor(14, 12, 20, 246))
        p.fillPath(path, glass)

        alpha = int(60 + 50 * getattr(self, "_phase", 0.5))
        p.setPen(QColor(ACCENT.red(), ACCENT.green(), ACCENT.blue(), alpha))
        p.drawPath(path)
        p.end()

    # --- скачивание и установка ---
    def _start(self) -> None:
        self.btn.setEnabled(False)
        self.btn.setText("СКАЧИВАНИЕ…")
        self.progress.setVisible(True)
        from robworld.services.updater import UpdateDownloader
        self._dl = UpdateDownloader(self._url)
        self._dl.progress.connect(self._on_progress)
        self._dl.error.connect(
            lambda m: (self.status.setText(f"Ошибка: {m}"),
                       self.btn.setEnabled(True),
                       self.btn.setText("ПОВТОРИТЬ")))
        self._dl.done.connect(self._install)
        self._dl.start()

    def _on_progress(self, done: int, total: int) -> None:
        if total:
            self.progress.setValue(int(done * 100 / total))
            self.status.setText(f"Скачано {done / 1_048_576:.1f} из "
                                f"{total / 1_048_576:.1f} МБ")

    def _install(self, new_exe: str) -> None:
        self.status.setText("Готово! Перезапускаюсь…")
        self.btn.setText("ПЕРЕЗАПУСК")
        from robworld.services.updater import apply_update
        apply_update(new_exe)
