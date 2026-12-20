"""RobWorld Installer — PRO Edition
Матовый фон-сцена, стеклянная карточка, свечение кнопки, плавный прогресс.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QLineF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QApplication, QFileDialog, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QProgressBar, QPushButton,
                             QVBoxLayout, QWidget)

from robworld import config
from robworld.core.paths import marker_path
from robworld.core.settings import Settings

# --- Конфигурация ---
APP_NAME = "Rob World"
SUPPORT_URL = "https://t.me/your_support"  # замени на свою ссылку


def default_install_dir() -> Path:
    """Папка установки по умолчанию: %LOCALAPPDATA%\\RW Launcher."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "RW Launcher"


def find_background() -> Path:
    """Ищет installer_bg.png: в ресурсах exe, пакета или рядом со скриптом."""
    here = Path(__file__).resolve()
    cands = [
        here.parent / "installer_bg.png",
        here.parent.parent / "resources" / "backgrounds" / "installer_bg.png",
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        base = Path(meipass)
        cands[:0] = [
            base / "robworld" / "resources" / "backgrounds" / "installer_bg.png",
            base / "resources" / "backgrounds" / "installer_bg.png",
        ]
    for c in cands:
        if c.exists():
            return c
    print("[installer] ФОН НЕ НАЙДЕН. Проверял пути:")
    for c in cands:
        print("  -", c)
    return cands[-1]


BG_PATH = find_background()

ACCENT = QColor(255, 59, 78)
ACCENT_DARK = QColor(219, 40, 58)
DONE = QColor(0, 200, 120)
TEXT_MAIN = QColor(240, 240, 245)
TEXT_DIM = QColor(160, 158, 170)


class GlassCard(QFrame):
    """Карточка-стекло: полупрозрачный градиент, тонкая обводка, блик сверху."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(540, 620)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)

        glass = QLinearGradient(0, 0, 0, self.height())
        glass.setColorAt(0.0, QColor(24, 20, 30, 225))
        glass.setColorAt(1.0, QColor(14, 12, 20, 235))
        p.fillPath(path, glass)

        pen = QColor(255, 255, 255, 32)
        p.setPen(pen)
        p.drawPath(path)

        # блик сверху
        glow = QLinearGradient(0, 0, 0, 130)
        glow.setColorAt(0.0, QColor(255, 59, 78, 70))
        glow.setColorAt(1.0, QColor(255, 59, 78, 0))
        p.setClipPath(path)
        p.fillRect(0, 0, self.width(), 130, glow)
        p.end()


class StepIndicator(QWidget):
    """Три шага с соединительными линиями: пройден — зелёный, активный — красный."""

    STEPS = ("Подготовка", "Загрузка", "Установка")

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(44)
        self._active = 0

    def set_step(self, index: int) -> None:
        self._active = max(0, min(len(self.STEPS) - 1, index))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        n = len(self.STEPS)
        gap = self.width() / n
        cy = 14.0
        for i, label in enumerate(self.STEPS):
            cx = gap * (i + 0.5)
            if i < self._active:
                color = DONE
            elif i == self._active:
                color = ACCENT
            else:
                color = QColor(255, 255, 255, 60)

            # линия к следующей точке
            if i < n - 1:
                nxt = gap * (i + 1.5)
                if i < self._active:
                    line = QColor(DONE.red(), DONE.green(), DONE.blue(), 140)
                else:
                    line = QColor(255, 255, 255, 40)
                p.setPen(line)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawLine(QLineF(cx + 8, cy, nxt - 8, cy))

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawEllipse(QRectF(cx - 6, cy - 6, 12, 12))
            if i == self._active:
                p.setBrush(Qt.BrushStyle.NoBrush)
                pen = QPen(color, 1.4)
                p.setPen(pen)
                p.drawEllipse(QRectF(cx - 9.5, cy - 9.5, 19, 19))

            p.setFont(self.font())
            p.setPen(TEXT_DIM if i > self._active else TEXT_MAIN)
            p.drawText(QRectF(cx - gap / 2, cy + 14, gap, 20),
                       Qt.AlignmentFlag.AlignHCenter, label)
        p.end()


class GlowButton(QPushButton):
    """Кнопка с градиентом; свечение при наведении рисуется краской, не CSS."""

    def __init__(self, text: str, parent=None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(56)
        self._hover = False
        self.setStyleSheet(
            "QPushButton { background: transparent; border: none;"
            "color: white; font-size: 15px; font-weight: 800; letter-spacing: 3px; }"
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

        if not self.isEnabled():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 26))
            p.drawRoundedRect(rect, 14, 14)
        elif self._hover:
            # свечение вокруг кнопки
            halo = QRectF(rect).adjusted(-7, -7, 7, 7)
            glow = QLinearGradient(0, 0, 0, self.height())
            glow.setColorAt(0.0, QColor(255, 80, 96, 190))
            glow.setColorAt(1.0, QColor(255, 59, 78, 190))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawRoundedRect(halo, 18, 18)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 80, 96))
            p.drawRoundedRect(rect, 14, 14)
        else:
            grad = QLinearGradient(0, 0, 0, self.height())
            grad.setColorAt(0.0, ACCENT)
            grad.setColorAt(1.0, ACCENT_DARK)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
            p.drawRoundedRect(rect, 14, 14)
        p.end()
        super().paintEvent(event)


class InstallerWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.install_dir = default_install_dir()
        self.is_installing = False
        self.drag_pos = None

        self._bg_pixmap = QPixmap(str(BG_PATH))
        if self._bg_pixmap.isNull():
            print("[installer] ФОН НЕ ЗАГРУЗИЛСЯ:", BG_PATH)

        self.setWindowTitle(f"{APP_NAME} — Установка")
        self.setFixedSize(800, 760)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addSpacing(46)
        root.addStretch(1)

        card = GlassCard()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(50, 40, 50, 30)
        cl.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel(f'<span style="color:{TEXT_MAIN.name()};">Rob</span>'
                       f'<span style="color:{ACCENT.name()};">World</span>')
        title.setStyleSheet("font-size: 32px; font-weight: 800;")
        header.addWidget(title)
        header.addStretch(1)
        version = QLabel(f"v{config.APP_VERSION}")
        version.setStyleSheet(f"color: {TEXT_DIM.name()}; font-size: 12px;")
        header.addWidget(version)
        cl.addLayout(header)

        subtitle = QLabel("Установка лаунчера на ваш компьютер")
        subtitle.setStyleSheet(f"color: {TEXT_DIM.name()}; font-size: 14px;")
        cl.addWidget(subtitle)

        cl.addSpacing(18)
        self.steps = StepIndicator()
        cl.addWidget(self.steps)
        cl.addSpacing(20)

        cap = QLabel("ПАПКА УСТАНОВКИ")
        cap.setStyleSheet(
            f"color: {TEXT_DIM.name()}; font-size: 11px; letter-spacing: 2px;")
        cl.addWidget(cap)

        path_row = QHBoxLayout()
        path_row.setSpacing(12)
        self.path_input = QLineEdit(str(self.install_dir))
        self.path_input.setMinimumHeight(48)
        self.path_input.setStyleSheet(
            "QLineEdit { background: rgba(0,0,0,0.40); color: white;"
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 12px;"
            "padding: 0 16px; font-size: 14px;"
            f"selection-background-color: {ACCENT.name()}; }}"
            "QLineEdit:focus { border-color: #ff3b4e; }")
        browse = QPushButton("ОБЗОР")
        browse.setCursor(Qt.CursorShape.PointingHandCursor)
        browse.setFixedSize(110, 48)
        browse.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.10); color: white;"
            "border-radius: 12px; font-weight: 700; font-size: 12px;"
            "letter-spacing: 1px; }"
            "QPushButton:hover { background: rgba(255,255,255,0.20); }"
            "QPushButton:pressed { background: rgba(255,255,255,0.30); }")
        browse.clicked.connect(self.browse_folder)
        path_row.addWidget(self.path_input, 1)
        path_row.addWidget(browse)
        cl.addLayout(path_row)

        cl.addSpacing(16)

        self.status_label = QLabel("Готов к установке")
        self.status_label.setStyleSheet(
            f"color: {TEXT_DIM.name()}; font-size: 12px;")
        cl.addWidget(self.status_label)

        self.progress = QProgressBar()
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(
            "QProgressBar { border-radius: 3px; background: rgba(255,255,255,0.10); }"
            f"QProgressBar::chunk {{ border-radius: 3px; background: {ACCENT.name()}; }}")
        self.progress.setVisible(False)
        cl.addWidget(self.progress)

        cl.addSpacing(14)

        self.install_btn = GlowButton("УСТАНОВИТЬ")
        self.install_btn.clicked.connect(self.start_installation)
        cl.addWidget(self.install_btn)

        cl.addStretch(1)

        footer = QHBoxLayout()
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl = QLabel("Возникли проблемы?")
        lbl.setStyleSheet(f"color: {TEXT_DIM.name()}; font-size: 12px;")
        link = QLabel(
            f"<a href='{SUPPORT_URL}' style='color: #ff3b4e;"
            f"text-decoration: none; font-weight: 600;'>Написать в поддержку</a>")
        link.setOpenExternalLinks(True)
        footer.addWidget(lbl)
        footer.addWidget(link)
        cl.addLayout(footer)

        root.addWidget(card, 0, Qt.AlignmentFlag.AlignHCenter)
        root.addSpacing(46)

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self.update_progress)
        self._progress_value = 0

    # --- фон: сцена на всё окно ---
    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 16, 16)
        p.setClipPath(path)

        if not self._bg_pixmap.isNull():
            scaled = self._bg_pixmap.scaled(
                self.size(), Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(self.rect(), scaled)
        else:
            p.fillRect(self.rect(), QColor(10, 10, 20))

        # мягкая виньетка по краям — фокус на карточке
        vignette = QLinearGradient(0, 0, 0, self.height())
        vignette.setColorAt(0.0, QColor(0, 0, 0, 70))
        vignette.setColorAt(0.5, QColor(0, 0, 0, 10))
        vignette.setColorAt(1.0, QColor(0, 0, 0, 110))
        p.fillRect(self.rect(), vignette)
        p.end()

    # --- перетаскивание окна ---
    def mousePressEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = (e.globalPosition().toPoint()
                             - self.frameGeometry().topLeft())

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        if self.drag_pos is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self.move(e.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        self.drag_pos = None

    # --- логика установки ---
    def browse_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Выберите папку установки", str(self.install_dir))
        if folder:
            chosen = Path(folder)
            # Добавляем подпапку RW Launcher, если пользователь выбрал её саму
            if chosen.name != "RW Launcher":
                chosen = chosen / "RW Launcher"
            self.install_dir = chosen
            self.path_input.setText(str(chosen))

    def start_installation(self) -> None:
        if self.is_installing:
            return
        self.is_installing = True
        # Путь берём из поля: покрыт и ручной ввод, и «ОБЗОР»
        self.install_dir = Path(self.path_input.text().strip())
        self.install_btn.setEnabled(False)
        self.install_btn.setText("ИДЁТ УСТАНОВКА…")
        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.steps.set_step(1)
        self.status_label.setText("Копирование файлов…")
        self._progress_value = 0
        self._timer.start()

    def update_progress(self) -> None:
        if self._progress_value >= 100:
            self._timer.stop()
            self._finish_install()
            return
        self._progress_value += 2
        self.progress.setValue(self._progress_value)

    def _finish_install(self) -> None:
        try:
            if getattr(sys, "frozen", False):
                # Собранный exe: копируем сам исполняемый файл в папку установки
                dst = self.install_dir / "RobWorld.exe"
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(sys.executable, dst)
            else:
                # Запуск из исходников: копируем пакет robworld
                src = Path(__file__).resolve().parent.parent
                dst = self.install_dir / "robworld"
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", ".venv", "dist", "build",
                    "installer"))

            # Маркер установки: по нему exe поймёт, что лаунчер уже установлен
            marker_path(self.install_dir).write_text(
                f"installed={config.APP_VERSION}\n", encoding="utf-8")
            Settings().set_install_dir(str(self.install_dir))

            self.steps.set_step(2)
            self.progress.setValue(100)
            self.status_label.setText("Готово! Лаунчер установлен.")
            self.install_btn.setEnabled(True)
            self.install_btn.setText("ЗАПУСТИТЬ ЛАУНЧЕР")
            try:
                self.install_btn.clicked.disconnect()
            except TypeError:
                pass
            self.install_btn.clicked.connect(self.launch_launcher)
        except Exception as e:
            self.status_label.setText(f"Ошибка установки: {e}")
            self.install_btn.setEnabled(True)
            self.install_btn.setText("ПОВТОРИТЬ")
            self.is_installing = False
            try:
                self.install_btn.clicked.disconnect()
            except TypeError:
                pass
            self.install_btn.clicked.connect(self.start_installation)

    def launch_launcher(self) -> None:
        if getattr(sys, "frozen", False):
            exe = self.install_dir / "RobWorld.exe"
            if exe.exists():
                subprocess.Popen([str(exe)], cwd=str(exe.parent))
                self.close()
                return
        else:
            pkg = self.install_dir / "robworld"
            if (pkg / "__main__.py").exists():
                subprocess.Popen([sys.executable, "-m", "robworld"],
                                 cwd=str(self.install_dir))
                self.close()
                return
        self.status_label.setText("Не удалось найти файл запуска.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = InstallerWindow()
    win.show()
    sys.exit(app.exec())
