"""Rob World — единый exe: при первом запуске устанавливает, дальше запускает лаунчер."""
import os
import sys
import webbrowser
from pathlib import Path

from PyQt6.QtCore import QSettings, QRectF, Qt
from PyQt6.QtGui import (QColor, QLinearGradient, QPainter,
                         QPainterPath, QPixmap, QRadialGradient)
from PyQt6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel,
                             QMessageBox, QProgressBar, QPushButton,
                             QVBoxLayout, QWidget)

from launcher.ui import (ACCENT, CORNER_RADIUS, STYLESHEET, LauncherWindow,
                         resource_path)

APP_NAME = "ROB WORLD"
INSTALLER_BG = "resources/installer_bg.png"
MARKER_FILE = "installed.flag"

# Связь с разработчиком при ошибке установки
SUPPORT_URL = "https://discord.gg/твоя-ссылка"
SUPPORT_EMAIL = "support@robworld.example"


def install_dir() -> Path:
    """Папка, из которой запущен exe (в dev-режиме — папка проекта)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def is_installed() -> bool:
    """Установлен ли лаунчер. Для exe главный признак — маркер рядом с ним."""
    settings = QSettings("RobWorld", "Launcher")
    flag = settings.value("installed", False, type=bool)
    if getattr(sys, "frozen", False):
        directory = install_dir()
        # Маркер лежит в папке установки. Он есть только у установленной копии,
        # у исходного скачанного exe его нет — ему положено показать установщик
        if (directory / MARKER_FILE).is_file():
            return True
        # Запасной признак: в реестре отметка стоит и рядом лежит наш exe
        return bool(flag) and (directory / "Rob World.exe").is_file()
    # Dev-режим (python main.py): ориентируемся на реестр
    return flag


class InstallerWindow(QWidget):
    """Окно установки. После установки exe сам себя копирует в выбранную папку."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"Установка {APP_NAME}")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(720, 460)
        self.setStyleSheet(STYLESHEET)
        self._drag = None
        self.settings = QSettings("RobWorld", "Launcher")

        bg_file = resource_path(INSTALLER_BG)
        self._bg = QPixmap(bg_file) if os.path.isfile(bg_file) else QPixmap()
        self._target = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "RobWorld"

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

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Скругление: клип до всего рисования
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

        grad = QLinearGradient(0, 0, self.width(), 0)
        grad.setColorAt(0.0, QColor(10, 6, 14, 235))
        grad.setColorAt(0.5, QColor(10, 6, 14, 170))
        grad.setColorAt(1.0, QColor(10, 6, 14, 60))
        painter.fillRect(self.rect(), grad)

    # ---------- Перетаскивание ----------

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

    def _install(self) -> None:
        self.install_btn.setEnabled(False)
        self.change_btn.setEnabled(False)
        self.status.setText("Устанавливаем...")
        QApplication.processEvents()
        try:
            self._do_install()
        except Exception as error:
            self._on_install_error(error)

    def _do_install(self) -> None:
        dst = self._target
        dst.mkdir(parents=True, exist_ok=True)

        if getattr(sys, "frozen", False):
            # Собранный exe копирует сам себя в папку установки
            src = Path(sys.executable)
            exe_dst = dst / "Rob World.exe"
            if src.resolve() != exe_dst.resolve():
                total = max(src.stat().st_size, 1)
                copied = 0
                with open(src, "rb") as fsrc, open(exe_dst, "wb") as fdst:
                    while True:
                        chunk = fsrc.read(1 << 20)
                        if not chunk:
                            break
                        fdst.write(chunk)
                        copied += len(chunk)
                        self.progress.setValue(int(copied / total * 85))
                        if copied % (32 << 20) < (1 << 20):
                            QApplication.processEvents()
        else:
            # Dev-режим: exe ещё не собран, только помечаем установку
            self.progress.setValue(70)

        self.status.setText("Создаём ярлыки...")
        QApplication.processEvents()
        self._make_shortcuts(dst)
        self.progress.setValue(100)

        # Маркер установки: по нему exe понимает, что уже установлен
        (dst / MARKER_FILE).write_text("Rob World installed", encoding="utf-8")
        self.settings.setValue("installed", True)
        self.settings.setValue("install_dir", str(dst))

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
        self.install_btn.clicked.connect(self.close)

    def _on_install_error(self, error: Exception) -> None:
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
            QApplication.clipboard().setText(report)
            QMessageBox.information(
                self, "Отчёт скопирован",
                "Описание ошибки скопировано в буфер обмена.\n"
                "Вставь его (Ctrl+V) в сообщение разработчику.",
            )
            try:
                webbrowser.open(SUPPORT_URL)
            except Exception:
                webbrowser.open(f"mailto:{SUPPORT_EMAIL}")

    def _make_shortcuts(self, dst: Path) -> None:
        """Ярлыки на рабочем столе и в меню Пуск (Windows)."""
        try:
            import winshell
            if getattr(sys, "frozen", False):
                target = dst / "Rob World.exe"
            else:
                target = Path(__file__).resolve()
            for base in (winshell.desktop(), winshell.start_menu()):
                with winshell.shortcut(str(Path(base) / f"{APP_NAME}.lnk")) as sc:
                    sc.path = str(target)
                    sc.working_directory = str(dst)
                    icon = Path(resource_path("resources/icon.ico"))
                    if icon.is_file():
                        sc.icon_location = str(icon)
        except Exception:
            pass


def main() -> int:
    app = QApplication(sys.argv)

    if not is_installed():
        installer = InstallerWindow()
        installer.show()
        app.exec()  # цикл установщика; при успехе он пишет маркер и флаг
        if not is_installed():
            return 0  # окно закрыли без установки — выходим тихо

    launcher = LauncherWindow()
    launcher.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
