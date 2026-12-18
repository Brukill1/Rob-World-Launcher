"""Rob World Installer — установщик лаунчера в стиле самого лаунчера."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import (QColor, QLinearGradient, QPainter,
                         QPainterPath, QPixmap, QRadialGradient)
from PyQt6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel,
                             QMessageBox, QProgressBar, QPushButton,
                             QVBoxLayout, QWidget)

APP_NAME = "ROB WORLD"
ACCENT = "#ff3b4e"
CORNER_RADIUS = 16
BASE_DIR = Path(__file__).resolve().parent
BG_PATH = BASE_DIR / "resources" / "installer_bg.png"

# Куда писать человеку при ошибке установки: впиши свою ссылку/почту
SUPPORT_URL = "https://discord.gg/твоя-ссылка"
SUPPORT_EMAIL = "support@robworld.example"

STYLESHEET = f"""
* {{ color: #ecebf2; font-family: "Segoe UI"; background: transparent; }}
QLabel#h1 {{ font-size: 34px; font-weight: 800; letter-spacing: 3px; }}
QLabel#muted {{ color: #a49dbb; font-size: 13px; }}
QLabel#kicker {{ color: {ACCENT}; font-size: 12px; font-weight: 700; letter-spacing: 3px; }}

QPushButton#main {{
    background-color: {ACCENT}; color: white; font-size: 16px;
    font-weight: 800; border: none; border-radius: 10px;
    padding: 13px 40px; text-align: center;
}}
QPushButton#main:hover {{ background-color: #ff5566; }}
QPushButton#main:disabled {{ background-color: #57323c; color: #b99ea7; }}

QPushButton#ghost {{
    background: transparent; color: #cfc9de; font-weight: 700;
    border: 1px solid rgba(255,255,255,0.15); border-radius: 10px;
    padding: 12px 28px;
}}
QPushButton#ghost:hover {{ border-color: {ACCENT}; color: white; }}

QProgressBar {{
    background-color: rgba(255,255,255,0.10); border: none;
    border-radius: 6px; text-align: center; color: white; font-size: 10px;
}}
QProgressBar::chunk {{ background-color: {ACCENT}; border-radius: 6px; }}

QLabel#pathBox {{
    background-color: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 8px; padding: 10px 12px; color: #a49dbb; font-size: 12px;
}}
QPushButton#close {{
    background: transparent; border: none; font-size: 15px;
    padding: 6px 14px; color: #9a94ad;
}}
QPushButton#close:hover {{ color: {ACCENT}; }}
"""


class InstallerWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"Установка {APP_NAME}")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(720, 460)
        self.setStyleSheet(STYLESHEET)
        self._drag = None
        self._bg = QPixmap(str(BG_PATH)) if BG_PATH.is_file() else QPixmap()
        self._target = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "RobWorld"

        root = QVBoxLayout(self)
        root.setContentsMargins(44, 28, 44, 32)
        root.setSpacing(14)

        top = QHBoxLayout()
        title = QLabel(APP_NAME)
        title.setStyleSheet(f"color: {ACCENT}; font-weight: 800; letter-spacing: 2px;")
        close_btn = QPushButton("✕")
        close_btn.setObjectName("close")
        close_btn.clicked.connect(self.close)
        top.addWidget(title)
        top.addStretch()
        top.addWidget(close_btn)
        root.addLayout(top)

        root.addStretch(3)

        self.kicker = QLabel("УСТАНОВКА")
        self.kicker.setObjectName("kicker")
        root.addWidget(self.kicker)

        self.head = QLabel("Добро пожаловать в Rob World")
        self.head.setObjectName("h1")
        root.addWidget(self.head)

        self.note = QLabel("Лаунчер установит игру и подготовит всё к запуску. Несколько секунд — и можно играть.")
        self.note.setObjectName("muted")
        root.addWidget(self.note)

        self.path_label = QLabel(str(self._target))
        self.path_label.setObjectName("pathBox")
        self.path_label.setWordWrap(True)
        root.addWidget(self.path_label)

        self.change_btn = QPushButton("Изменить папку...")
        self.change_btn.setObjectName("ghost")
        self.change_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.change_btn.clicked.connect(self._choose_dir)
        row = QHBoxLayout()
        row.addWidget(self.change_btn)
        row.addStretch()
        root.addLayout(row)

        root.addSpacing(10)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(12)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)

        self.status = QLabel("Готов к установке")
        self.status.setObjectName("muted")
        root.addWidget(self.status)

        root.addStretch(2)

        self.install_btn = QPushButton("УСТАНОВИТЬ")
        self.install_btn.setObjectName("main")
        self.install_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.install_btn.clicked.connect(self._install)
        brow = QHBoxLayout()
        brow.addWidget(self.install_btn)
        brow.addStretch()
        root.addLayout(brow)

        root.addStretch(1)

    # ---------- Фон ----------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        path = QPainterPath()
        path.addRoundedRect(
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            CORNER_RADIUS, CORNER_RADIUS,
        )
        painter.setClipPath(path)
        if not self._bg.isNull():
            scaled = self._bg.scaled(
                self.width(), self.height(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(
                (self.width() - scaled.width()) // 2,
                (self.height() - scaled.height()) // 2,
                scaled,
            )
        else:
            painter.fillRect(self.rect(), QColor("#0d0912"))
            glow1 = QRadialGradient(self.width() * 0.85, self.height() * 0.2, 420)
            glow1.setColorAt(0.0, QColor(255, 59, 78, 60))
            glow1.setColorAt(1.0, QColor(255, 59, 78, 0))
            painter.fillRect(self.rect(), glow1)
            glow2 = QRadialGradient(self.width() * 0.1, self.height() * 1.1, 500)
            glow2.setColorAt(0.0, QColor(120, 40, 160, 50))
            glow2.setColorAt(1.0, QColor(120, 40, 160, 0))
            painter.fillRect(self.rect(), glow2)
            painter.save()
            pen_path = QPainterPath()
            band = QRectF(-100, self.height() * 0.55, self.width() * 1.4, 90)
            pen_path.moveTo(band.left(), band.bottom())
            pen_path.lineTo(band.right(), band.top() - 40)
            painter.setPen(Qt.PenStyle.NoPen)
            for i, alpha in enumerate((14, 10, 7)):
                painter.setBrush(QColor(255, 59, 78, alpha))
                painter.translate(0, -60 - i * 70)
                painter.drawPath(pen_path)
            painter.restore()

        grad = QLinearGradient(0, 0, self.width(), 0)
        grad.setColorAt(0.0, QColor(10, 6, 14, 235))
        grad.setColorAt(0.5, QColor(10, 6, 14, 170))
        grad.setColorAt(1.0, QColor(10, 6, 14, 60))
        painter.fillRect(self.rect(), grad)

    # ---------- Перетаскивание окна ----------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag is not None:
            self.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _event) -> None:
        self._drag = None

    # ---------- Установка ----------

    def _choose_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Куда установить", str(self._target))
        if chosen:
            self._target = Path(chosen) / "Rob World"
            self.path_label.setText(str(self._target))

    def _find_built_exe(self) -> Path | None:
        """Ищем собранный exe: сначала рядом с установщиком, потом в dist."""
        candidates = [
            BASE_DIR / "RobWorld.exe",
            BASE_DIR / "dist" / "RobWorld.exe",
        ]
        for path in candidates:
            if path.is_file():
                return path
        dist = BASE_DIR / "dist"
        if dist.is_dir():
            for exe in dist.glob("*.exe"):
                return exe
        return None

    def _install(self) -> None:
        self.install_btn.setEnabled(False)
        self.change_btn.setEnabled(False)
        self.status.setText("Копируем файлы...")
        QApplication.processEvents()
        try:
            self._do_install()
        except Exception as error:
            self._on_install_error(error)

    def _do_install(self) -> None:
        src = BASE_DIR
        dst = self._target
        dst.mkdir(parents=True, exist_ok=True)

        skip = {"__pycache__", ".venv", "venv", ".git", "build", "installer.py"}
        items = [p for p in src.rglob("*") if not any(part in skip for part in p.parts)]
        total = max(len(items), 1)
        for i, item in enumerate(items):
            rel = item.relative_to(src)
            if rel == Path("installer.py"):
                continue
            dest = dst / rel
            if item.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                shutil.copy2(item, dest)
            self.progress.setValue(int((i + 1) / total * 70))
            if i % 20 == 0:
                QApplication.processEvents()

        # Копируем собранный exe из dist в папку установки
        self.status.setText("Копируем лаунчер...")
        QApplication.processEvents()
        built = self._find_built_exe()
        if built is not None:
            shutil.copy2(built, dst / built.name)
        self.progress.setValue(90)

        self._make_shortcuts(dst)
        self.progress.setValue(100)
        self.status.setText("Установка завершена")
        self.kicker.setText("ГОТОВО")
        self.head.setText("Rob World установлен")
        self.note.setText("Ярлык создан на рабочем столе. Приятной игры!")
        self.install_btn.setText("ЗАПУСТИТЬ")
        self.install_btn.setEnabled(True)
        try:
            self.install_btn.clicked.disconnect()
        except TypeError:
            pass

        exe = next((p for p in dst.glob("*.exe") if "unins" not in p.name.lower()), None)
        if exe is not None:
            self.install_btn.clicked.connect(lambda: self._launch_exe(exe))
        elif (dst / "main.py").is_file():
            # Дев-режим: exe не собран, запускаем исходники тем же Python
            self.install_btn.clicked.connect(
                lambda: subprocess.Popen([sys.executable, str(dst / "main.py")],
                                         cwd=str(dst)))
        else:
            self._on_install_error(
                RuntimeError("Не найден RobWorld.exe. Собери его командой pyinstaller "
                             "и запусти установщик заново."))

    def _launch_exe(self, exe: Path) -> None:
        subprocess.Popen([str(exe)], cwd=str(exe.parent))
        self.close()

    def _on_install_error(self, error: Exception) -> None:
        """Ошибка установки: показываем окно с возможностью связаться с разработчиком."""
        import traceback
        details = "".join(traceback.format_exception(error)).strip()

        self.progress.setValue(0)
        self.status.setText("Ошибка установки")
        self.install_btn.setEnabled(True)
        self.change_btn.setEnabled(True)

        box = QMessageBox(self)
        box.setWindowTitle("Ошибка установки")
        box.setIcon(QMessageBox.Icon.Critical)
        box.setText("Не удалось установить Rob World.")
        box.setInformativeText(str(error))
        box.setDetailedText(details)

        contact = box.addButton("Связаться с разработчиком",
                                QMessageBox.ButtonRole.ActionRole)
        box.addButton("Закрыть", QMessageBox.ButtonRole.RejectRole)
        box.exec()

        if box.clickedButton() is contact:
            report = (
                f"Ошибка установки Rob World\n\n{details}\n\n"
                f"Путь установки: {self._target}"
            )
            clipboard = QApplication.clipboard()
            clipboard.setText(report)
            QMessageBox.information(
                self, "Отчёт скопирован",
                "Описание ошибки скопировано в буфер обмена.\n"
                "Вставь его (Ctrl+V) в сообщение разработчику.",
            )
            try:
                import webbrowser
                webbrowser.open(SUPPORT_URL)
            except Exception:
                webbrowser.open(f"mailto:{SUPPORT_EMAIL}")

    def _make_shortcuts(self, dst: Path) -> None:
        """Ярлыки на рабочем столе и в меню Пуск (Windows)."""
        try:
            import winshell  # pip install winshell pywin32
            exe = next((p for p in dst.glob("*.exe")
                        if "unins" not in p.name.lower()), None)
            target = exe if exe is not None else dst / "main.py"
            for base in (winshell.desktop(), winshell.start_menu()):
                with winshell.shortcut(str(Path(base) / f"{APP_NAME}.lnk")) as sc:
                    sc.path = str(target)
                    sc.working_directory = str(dst)
                    sc.icon_location = str(dst / "resources" / "icon.ico")
        except Exception:
            pass


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InstallerWindow()
    window.show()
    sys.exit(app.exec())
