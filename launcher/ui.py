"""Rob World Launcher — интерфейс. Логика запуска осталась в core.py."""
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

from PyQt6.QtCore import (QEasingCurve, QObject, QParallelAnimationGroup,
                          QPoint, QPropertyAnimation, pyqtSignal, QRectF,
                          QSettings, Qt, QTimer, QUrl)
from PyQt6.QtGui import (QColor, QDesktopServices, QLinearGradient,
                         QPainter, QPainterPath, QPixmap)
from PyQt6.QtWidgets import (QApplication, QCheckBox, QDialog, QFrame,
                             QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                             QLineEdit, QMenu, QMessageBox, QPlainTextEdit,
                             QProgressBar, QPushButton, QScrollArea,
                             QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

from . import core
from . import integrity
from . import remote
from . import server_status
from . import updater
from .bridge import Bridge

APP_NAME = "ROB WORLD"
ACCENT = "#ff3b4e"
CORNER_RADIUS = 16

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# В собранном exe путь к папке лаунчера — папка с самим exe
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))


def resource_path(relative: str) -> str:
    """Путь к ресурсу: в exe — временная папка PyInstaller, в dev — папка проекта."""
    base = getattr(sys, "_MEIPASS", BASE_DIR)
    return os.path.join(base, relative)


BG_PATH = resource_path(os.path.join("resources", "background.png"))

# Замени на адрес своего сервера — по нему лаунчер опрашивает онлайн
SERVER_NAME = "ROB WORLD"
SERVER_HOST = "play.funtimez.ru"
SERVER_PORT = 25565

# Замени заглушки на реальные ссылки проекта
LINKS = {
    "Discord": "https://discord.gg/твоя-ссылка",
    "Telegram": "https://t.me/твоя-ссылка",
    "Wiki": "https://wiki.robworld.example",
    "Сайт": "https://robworld.example",
}

# Локальные новости, показываются пока сервер с news.json недоступен
FALLBACK_NEWS = [
    {"date": "12 декабря", "title": "Ограбление банка — уже скоро",
     "text": "Собирай команду, планируй маршрут отхода и помни: сирена — это не звук, "
             "это предупреждение. Сезонный ивент откроется вместе с новой картой.",
     "image": "news_bank.png"},
    {"date": "8 декабря", "title": "Отмывочная машина в деле",
     "text": "Грязные криминальные деньги теперь можно превратить в чистые — если есть "
             "RobberMask и немного терпения. Доход зависит от слаженности банды.",
     "image": "news_launder.png"},
    {"date": "1 декабря", "title": "Чёрный рынок открыт",
     "text": "Blueprints и редкие чертежи теперь продаются за наличку. Курс меняется "
             "каждый день — следи за ценами или плати спекулянтам вдвое.",
     "image": "news_market.png"},
]

STYLESHEET = f"""
* {{
    color: #ecebf2;
    font-family: "Segoe UI";
    background: transparent;
}}
QLabel#logo {{
    font-size: 19px; font-weight: 800; letter-spacing: 2px;
    color: {ACCENT};
}}
QLabel#h1 {{ font-size: 44px; font-weight: 800; letter-spacing: 3px; }}
QLabel#h2 {{ font-size: 20px; font-weight: 700; }}
QLabel#muted {{ color: #a49dbb; font-size: 12px; }}
QLabel#kicker {{
    color: {ACCENT}; font-size: 13px; font-weight: 700; letter-spacing: 3px;
}}
QLabel#section {{
    color: #a49dbb; font-size: 12px; font-weight: 700; letter-spacing: 2px;
}}
QLabel#chip {{
    color: {ACCENT}; font-size: 11px; font-weight: 700; letter-spacing: 2px;
}}
QLabel#newsHead {{
    font-size: 22px; font-weight: 800; color: white;
}}
QLabel#serverStatus {{ font-size: 12px; }}
QLabel#dangerTitle {{
    color: {ACCENT}; font-size: 12px; font-weight: 700; letter-spacing: 2px;
}}

QPushButton {{
    background: transparent; border: none; border-radius: 8px;
    padding: 11px 14px; text-align: left; font-size: 14px; color: #cfc9de;
}}
QPushButton:hover {{ background-color: rgba(255, 255, 255, 0.08); color: white; }}
QPushButton#navActive {{
    background-color: rgba(255, 59, 78, 0.16);
    color: white; font-weight: 700;
    border-left: 3px solid {ACCENT};
}}

QPushButton#play {{
    background-color: {ACCENT}; color: white; font-size: 19px;
    font-weight: 800; border: none; border-radius: 12px;
    padding: 15px 58px; text-align: center;
}}
QPushButton#play:hover {{ background-color: #ff5566; }}
QPushButton#play:disabled {{ background-color: #57323c; color: #b99ea7; }}

QPushButton#ghost {{
    background: transparent; color: #cfc9de; font-weight: 600;
    border: 1px solid rgba(255, 255, 255, 0.2); border-radius: 8px;
    padding: 10px 16px; text-align: center;
}}
QPushButton#ghost:hover {{ border-color: {ACCENT}; color: white; }}

QPushButton#danger {{
    background: transparent; color: #ff8a94; font-weight: 700;
    border: 1px solid {ACCENT}; border-radius: 8px;
    padding: 10px 16px; text-align: center;
}}
QPushButton#danger:hover {{ background-color: {ACCENT}; color: white; }}

QPushButton#close, QPushButton#min {{
    background: transparent; border: none; font-size: 15px;
    padding: 6px 14px; color: #9a94ad;
}}
QPushButton#close:hover {{ color: {ACCENT}; }}
QPushButton#min:hover {{ color: white; }}

QProgressBar {{
    background-color: rgba(255, 255, 255, 0.10); border: none;
    border-radius: 6px; text-align: center; color: white; font-size: 10px;
}}
QProgressBar::chunk {{ background-color: {ACCENT}; border-radius: 6px; }}

QLineEdit, QSpinBox {{
    background-color: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 8px; padding: 8px 10px; font-size: 14px;
}}
QLineEdit:focus, QSpinBox:focus {{ border-color: {ACCENT}; }}

QLineEdit#nickInput {{
    background: transparent; border: none; padding: 0;
    font-size: 13px; color: #ecebf2;
}}
QLineEdit#nickInput:focus {{ border: none; }}

QLineEdit#pathEdit {{
    background-color: rgba(255, 255, 255, 0.04);
    color: #a49dbb; font-size: 12px;
    border: 1px dashed rgba(255, 255, 255, 0.15);
    border-radius: 8px; padding: 8px 10px;
}}

QCheckBox {{
    spacing: 10px; font-size: 14px; color: #cfc9de;
}}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px;
    border: 1px solid rgba(255, 255, 255, 0.25);
    background: rgba(255, 255, 255, 0.05);
}}
QCheckBox::indicator:checked {{
    background: {ACCENT}; border-color: {ACCENT};
    image: url(none);
}}

QFrame#nickBox {{
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 10px;
}}
QFrame#nickBox:focus {{ border-color: {ACCENT}; }}

QFrame#dangerZone {{
    background-color: rgba(255, 59, 78, 0.06);
    border: 1px solid rgba(255, 59, 78, 0.55);
    border-radius: 10px;
}}

QFrame#panel {{
    background-color: rgba(15, 11, 19, 232);
    border: 1px solid rgba(255, 255, 255, 0.07); border-radius: 14px;
}}
QFrame#card {{
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px;
}}

QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{
    background: rgba(255, 255, 255, 0.15); border-radius: 4px; min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

QLabel#sidebarLogo {{
    font-size: 17px; font-weight: 800; letter-spacing: 3px;
    color: {ACCENT}; padding: 6px 10px 0 10px;
}}
QPlainTextEdit#console {{
    background-color: rgba(10, 8, 14, 200);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 10px;
    font-family: Consolas;
    font-size: 12px;
    color: #cfe8d4;
}}

"""


class TitleBar(QWidget):
    """Шапка окна: логотип, версия, свернуть/закрыть, перетаскивание."""

    def __init__(self, window: "LauncherWindow") -> None:
        super().__init__(window)
        self._window = window
        self._drag = None
        self.setFixedHeight(48)

        logo = QLabel(APP_NAME)
        logo.setObjectName("logo")

        version = QLabel(f"v. {remote.LAUNCHER_VERSION}")
        version.setStyleSheet("font-size: 12px; color: #6f6884; margin-right: 8px;")

        min_btn = QPushButton("–")
        min_btn.setObjectName("min")
        min_btn.clicked.connect(window.showMinimized)

        close_btn = QPushButton("✕")
        close_btn.setObjectName("close")
        close_btn.clicked.connect(window.close)

        row = QHBoxLayout(self)
        row.setContentsMargins(24, 4, 4, 4)
        row.addWidget(logo)
        row.addStretch()
        row.addWidget(version)
        row.addWidget(min_btn)
        row.addWidget(close_btn)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag is not None:
            self._window.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _event) -> None:
        self._drag = None


class StatusDot(QWidget):
    """Пульсирующий индикатор состояния сервера."""

    COLORS = {
        "online": "#2ecc71",
        "offline": "#ff3b4e",
        "loading": "#f1c40f",
    }

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(14, 14)
        self._color = QColor(self.COLORS["loading"])
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def set_state(self, state: str) -> None:
        self._color = QColor(self.COLORS.get(state, self.COLORS["loading"]))

    def _tick(self) -> None:
        self._phase = (self._phase + 0.06) % (2 * math.pi)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        halo = QColor(self._color)
        halo.setAlpha(int(90 + 80 * (0.5 + 0.5 * math.sin(self._phase))))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(self.rect().adjusted(-2, -2, 2, 2))
        painter.setBrush(self._color)
        painter.drawEllipse(self.rect().adjusted(3, 3, -3, -3))


class CoverImageLabel(QLabel):
    """Фотокарточка новости: заполняет ширину, фиксированная высота,
    лишнее обрезается по центру, углы скруглены."""

    def __init__(self, pixmap: QPixmap, height: int = 240) -> None:
        super().__init__()
        self._pixmap = pixmap
        self._height = height
        self.setFixedHeight(height)
        self.setMinimumHeight(height)

    def paintEvent(self, _event) -> None:
        if self._pixmap.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Скруглённая рамка-клип
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 10, 10)
        painter.setClipPath(path)

        # Cover: масштабируем так, чтобы заполнить всю область, центр оставляем
        w, h = self.width(), self._height
        scale = max(w / self._pixmap.width(), h / self._pixmap.height())
        scaled = self._pixmap.scaled(
            int(self._pixmap.width() * scale),
            int(self._pixmap.height() * scale),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = (w - scaled.width()) // 2
        y = (h - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)


class UpdateDialog(QDialog):
    """Окно обновления: прогресс скачивания, скорость, остаток времени."""

    class Signals(QObject):
        progress = pyqtSignal(int, int)
        stage = pyqtSignal(str)
        done = pyqtSignal(str)

    def __init__(self, parent, info: dict) -> None:
        super().__init__(parent)
        self.setWindowTitle("Обновление Rob World")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint |
                            Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(460, 260)

        self.info = info
        self._cancelled = False
        self._last_copied = 0
        self._last_time = time.monotonic()
        self._downloaded_path = ""

        self.signals = self.Signals()
        self.signals.progress.connect(self._on_progress)
        self.signals.stage.connect(self._on_stage)
        self.signals.done.connect(self._on_done)

        # Тёмная подложка вместо прозрачности диалога
        bg = QFrame(self)
        bg.setObjectName("panel")
        bg.setGeometry(self.rect())
        bg.setStyleSheet(self.parent().styleSheet())

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 22)
        root.setSpacing(10)

        title = QLabel("ОБНОВЛЕНИЕ ЛАУНЧЕРА")
        title.setStyleSheet(
            f"font-size: 17px; font-weight: 800; letter-spacing: 3px; color: {ACCENT};")
        root.addWidget(title)

        version = QLabel(
            f"Версия {remote.LAUNCHER_VERSION}  →  {info.get('version', '?')}")
        version.setObjectName("muted")
        root.addWidget(version)

        if info.get("notes"):
            notes = QLabel(str(info["notes"]))
            notes.setObjectName("muted")
            notes.setWordWrap(True)
            root.addWidget(notes)

        root.addSpacing(6)

        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(12)
        self.bar.setRange(0, 1000)
        root.addWidget(self.bar)

        self.detail = QLabel("Подготовка к скачиванию...")
        self.detail.setObjectName("muted")
        root.addWidget(self.detail)

        root.addStretch(1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.setObjectName("ghost")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setFixedWidth(130)
        cancel_btn.clicked.connect(self._cancel)
        btn_row.addWidget(cancel_btn)
        root.addLayout(btn_row)

    def start(self) -> None:
        """Показать окно и начать скачивание в фоне."""
        threading.Thread(
            target=self._worker, args=(self.signals,), daemon=True).start()
        self.exec()

    def _cancel(self) -> None:
        self._cancelled = True
        self.reject()

    def is_cancelled(self) -> bool:
        return self._cancelled

    def _worker(self, signals) -> None:
        try:
            def on_progress(copied: int, total: int) -> None:
                if self._cancelled:
                    raise InterruptedError("Обновление отменено")
                signals.progress.emit(copied, total)

            signals.stage.emit("Скачивание...")
            path = updater.download(
                self.info["url"], BASE_DIR, on_progress=on_progress)
            signals.stage.emit("Устанавливаем...")
            self._downloaded_path = path
            signals.done.emit(path)
        except InterruptedError:
            signals.done.emit("")
        except Exception as error:
            try:
                self.parent()._log(f"Ошибка обновления: {error}")
            except Exception:
                pass
            signals.done.emit("")

    # ---------- Обновление вида ----------

    def _on_stage(self, text: str) -> None:
        self.detail.setText(text)

    def _on_progress(self, copied: int, total: int) -> None:
        total = max(total, 1)
        self.bar.setValue(int(copied / total * 1000))

        now = time.monotonic()
        dt = now - self._last_time
        speed = 0.0
        if dt > 0.2:
            speed = (copied - self._last_copied) / dt
            self._last_copied = copied
            self._last_time = now

        mb_done = copied / 1024 / 1024
        mb_total = total / 1024 / 1024
        if speed > 1024:
            eta = (total - copied) / speed
            self.detail.setText(
                f"{mb_done:.1f} из {mb_total:.1f} МБ  ·  "
                f"{speed / 1024 / 1024:.1f} МБ/с  ·  "
                f"осталось ~{max(int(eta), 0)} сек")
        else:
            self.detail.setText(f"{mb_done:.1f} из {mb_total:.1f} МБ")

    def _on_done(self, path: str) -> None:
        if path:
            self.detail.setText("Готово! Перезапускаем лаунчер...")
            QTimer.singleShot(600, self.accept)
        else:
            if self._cancelled:
                self.parent()._log("Обновление отменено")
            else:
                self.parent()._log("Не удалось скачать обновление")
            self.reject()


class LauncherWindow(QWidget):
    PULSE_THRESHOLD_DEFAULT = 80  # % заполненности, с которой пульсирует кнопка

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1060, 660)
        self.setMinimumSize(940, 600)
        self.setStyleSheet(STYLESHEET)
        self._max = 1
        self._progress_anim = None
        self._page_anim = None
        self._pulse_anim = None
        self._entrance_done = False
        self._intro_widgets = []
        self._bg = QPixmap(BG_PATH) if os.path.isfile(BG_PATH) else QPixmap()

        self.settings = QSettings("RobWorld", "Launcher")
        self.bridge = Bridge()
        self.bridge.status.connect(self._on_status)
        self.bridge.progress.connect(self._on_progress)
        self.bridge.finished.connect(self._on_finished)
        self.bridge.server_status.connect(self._on_server_status)
        self.bridge.news.connect(self._on_news)
        self.bridge.log.connect(self._on_log)
        self.bridge.update_found.connect(self._on_update_found)
        self.bridge.integrity.connect(self._on_integrity)

        self._build_sidebar()
        self._build_pages()

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.sidebar)
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(TitleBar(self))
        right.addWidget(self.pages, 1)
        root.addLayout(right, 1)

        self._load_settings()
        self._center()
        self.fade_in()

        # Бегущая полоса прогресса на время запуска
        self._busy_timer = QTimer(self)
        self._busy_timer.timeout.connect(self._busy_step)
        self._busy_pos = 0

        # Статус сервера: сразу и по интервалу из настроек
        self._poll_server_status()
        self._server_timer = QTimer(self)
        self._server_timer.timeout.connect(self._poll_server_status)
        poll_sec = int(self.settings.value("poll_sec", 60))
        self._server_timer.start(max(poll_sec, 10) * 1000)

        # Новости и обновление — всегда в фоне при старте
        self._fetch_news()
        self._check_updates()

        # Проверка целостности — только если включена в настройках
        if self.settings.value("integrity_check", True, type=bool):
            threading.Thread(target=self._integrity_worker, daemon=True).start()
        else:
            self._log("Проверка целостности отключена в настройках")

    # ---------- Фон ----------

    def paintEvent(self, _event) -> None:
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
            painter.drawPixmap(0, 0, scaled)
        else:
            painter.fillRect(self.rect(), QColor("#14101a"))

        grad = QLinearGradient(0, 0, self.width(), 0)
        grad.setColorAt(0.0, QColor(10, 6, 14, 235))
        grad.setColorAt(0.45, QColor(10, 6, 14, 150))
        grad.setColorAt(1.0, QColor(10, 6, 14, 40))
        painter.fillRect(self.rect(), grad)

    # ---------- Панель слева ----------

    def _build_sidebar(self) -> None:
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(235)
        self.sidebar.setStyleSheet(
            "QWidget { background-color: rgba(16, 11, 22, 210);"
            " border-right: 1px solid rgba(255,255,255,0.06);"
            f" border-top-left-radius: {CORNER_RADIUS}px;"
            f" border-bottom-left-radius: {CORNER_RADIUS}px; }}"
        )
        self.sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        lay = QVBoxLayout(self.sidebar)
        lay.setContentsMargins(14, 18, 14, 14)
        lay.setSpacing(4)

        # Логотип проекта: картинка, если есть, иначе текст
        logo_path = resource_path(os.path.join("resources", "logo.png"))
        logo_added = False
        if os.path.isfile(logo_path):
            pixmap = QPixmap(logo_path)
            if not pixmap.isNull():
                scaled = pixmap.scaledToWidth(180, Qt.TransformationMode.SmoothTransformation)
                logo_image = QLabel()
                logo_image.setPixmap(scaled)
                logo_image.setAlignment(Qt.AlignmentFlag.AlignLeft)
                lay.addWidget(logo_image)
                lay.addSpacing(14)
                logo_added = True
        if not logo_added:
            lay.addWidget(self._text_logo())
            lay.addSpacing(14)

        # Онлайн сервера — сразу под логотипом
        server_row = QHBoxLayout()
        server_row.setContentsMargins(6, 0, 6, 0)
        server_row.setSpacing(8)
        self.status_dot = StatusDot()
        server_row.addWidget(self.status_dot)
        self.server_status_label = QLabel("Проверяем...")
        self.server_status_label.setObjectName("serverStatus")
        server_row.addWidget(self.server_status_label, 1)
        lay.addLayout(server_row)
        lay.addSpacing(12)

        self.nav_buttons: dict[str, QPushButton] = {}
        rows = [
            ("▶  Играть", self._open_play),
            ("📰  Новости", lambda: self._open_page(1)),
            ("🌐  Соцсети", self._open_social),
            ("🖥  Журнал", lambda: self._open_page(3)),
            ("⚙  Настройки", lambda: self._open_page(2)),
        ]

        for name, handler in rows:
            btn = QPushButton(name)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(handler)
            btn.clicked.connect(lambda _=False, n=name: self._mark_active(n))
            self.nav_buttons[name] = btn
            lay.addWidget(btn)

        # Раздвигатель: прижимает блок ника к самому низу
        lay.addStretch(1)

        # Ввод ника прямо в панели
        nick_box = QFrame()
        nick_box.setObjectName("nickBox")
        nb = QHBoxLayout(nick_box)
        nb.setContentsMargins(12, 8, 12, 8)
        nb.setSpacing(8)
        icon = QLabel("👤")
        self.nick_input = QLineEdit(self.settings.value("nick", ""))
        self.nick_input.setPlaceholderText("Введите свой ник")
        self.nick_input.setMaxLength(16)
        self.nick_input.setObjectName("nickInput")
        self.nick_input.setFrame(False)
        self.nick_input.editingFinished.connect(self._on_nick_saved)
        nb.addWidget(icon)
        nb.addWidget(self.nick_input, 1)
        lay.addWidget(nick_box)

        self._mark_active("▶  Играть")

    def _text_logo(self) -> QLabel:
        logo = QLabel(APP_NAME)
        logo.setObjectName("sidebarLogo")
        return logo

    # ---------- Страницы ----------

    def _build_pages(self) -> None:
        self.pages = QStackedWidget()

        # Главная
        play_page = QWidget()
        lay = QVBoxLayout(play_page)
        lay.setContentsMargins(44, 24, 44, 36)
        lay.addStretch(4)
        kicker = QLabel("MINECRAFT 1.21.11")
        kicker.setObjectName("kicker")
        lay.addWidget(kicker)
        title = QLabel(APP_NAME)
        title.setObjectName("h1")
        lay.addWidget(title)
        tagline = QLabel("Успей скрыться до рассвета.")
        tagline.setObjectName("muted")
        lay.addSpacing(4)
        lay.addWidget(tagline)
        lay.addSpacing(20)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(12)
        self.progress.setFixedWidth(420)
        lay.addWidget(self.progress)
        lay.addSpacing(14)
        self.play_btn = QPushButton("ИГРАТЬ")
        self.play_btn.setObjectName("play")
        self.play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_btn.setFixedWidth(260)
        self.play_btn.clicked.connect(self.play)
        row = QHBoxLayout()
        row.addWidget(self.play_btn)
        row.addStretch()
        lay.addLayout(row)
        lay.addSpacing(12)
        self.status_label = QLabel("Готов к запуску")
        self.status_label.setObjectName("muted")
        lay.addWidget(self.status_label)
        self.pages.addWidget(play_page)

        self._intro_widgets = [kicker, title, tagline, self.progress,
                               self.play_btn, self.status_label]

        self.pages.addWidget(self._build_news_page())
        self.pages.addWidget(self._build_settings_page())
        self.pages.addWidget(self._build_console_page())

    def _news_card(self, date: str, title: str, text: str, image: str = "") -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 16, 20, 18)
        cl.setSpacing(10)

        # Дата над заголовком — мелким акцентным
        chip = QLabel(date.upper())
        chip.setObjectName("chip")
        cl.addWidget(chip)

        # Крупный заголовок
        head = QLabel(title)
        head.setObjectName("newsHead")
        head.setWordWrap(True)
        cl.addWidget(head)

        # Фотокарточка сразу после заголовка
        if image:
            pixmap = self._load_news_image(image)
            if not pixmap.isNull():
                cl.addWidget(CoverImageLabel(pixmap, height=240))

        # Текст под фотографией
        body = QLabel(text)
        body.setObjectName("muted")
        body.setWordWrap(True)
        cl.addWidget(body)

        return card

    def _load_news_image(self, image: str) -> QPixmap:
        """Картинка новости: локальный файл или URL с кешированием в папке игры."""
        if image.startswith("http"):
            import hashlib
            cache_dir = os.path.join(core.game_dir(), "news_cache")
            os.makedirs(cache_dir, exist_ok=True)
            name = hashlib.md5(image.encode()).hexdigest() + ".png"
            path = os.path.join(cache_dir, name)
            if not os.path.isfile(path):
                try:
                    request = urllib.request.Request(
                        image, headers={"User-Agent": "RobWorldLauncher"})
                    with urllib.request.urlopen(request, timeout=15) as response:
                        with open(path, "wb") as f:
                            f.write(response.read())
                except Exception:
                    self._log(f"Картинка новости не скачалась: {image}")
                    return QPixmap()
            return QPixmap(path)
        # Локальный файл из ресурсов лаунчера
        path = resource_path(os.path.join("resources", "news", image))
        return QPixmap(path) if os.path.isfile(path) else QPixmap()

    def _build_news_page(self) -> QWidget:
        wrapper = QWidget()
        wl = QVBoxLayout(wrapper)
        wl.setContentsMargins(36, 24, 36, 28)
        panel = QFrame()
        panel.setObjectName("panel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(26, 22, 26, 22)
        pl.setSpacing(14)
        pl.addWidget(self._header("Новости проекта"))
        subtitle = QLabel("Что нового в Rob World")
        subtitle.setObjectName("muted")
        pl.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        container = QWidget()
        self._news_layout = QVBoxLayout(container)
        self._news_layout.setContentsMargins(0, 4, 0, 0)
        self._news_layout.setSpacing(18)
        self._news_layout.addStretch(1)
        scroll.setWidget(container)
        pl.addWidget(scroll, 1)

        wl.addWidget(panel, 1)
        self._populate_news(FALLBACK_NEWS)
        return wrapper

    def _populate_news(self, items: list) -> None:
        while self._news_layout.count() > 1:
            item = self._news_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for record in items:
            self._news_layout.addWidget(
                self._news_card(str(record.get("date", "")),
                                str(record.get("title", "")),
                                str(record.get("text", "")),
                                str(record.get("image", ""))))

    def _build_settings_page(self) -> QWidget:
        wrapper = QWidget()
        wl = QVBoxLayout(wrapper)
        wl.setContentsMargins(36, 24, 36, 28)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        panel = QFrame()
        panel.setObjectName("panel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(26, 22, 26, 22)
        pl.setSpacing(10)
        scroll.setWidget(panel)
        wl.addWidget(scroll, 1)

        pl.addWidget(self._header("Настройки"))

        def section(name: str) -> None:
            label = QLabel(name.upper())
            label.setObjectName("section")
            pl.addSpacing(8)
            pl.addWidget(label)

        def row(name: str, widget) -> None:
            r = QHBoxLayout()
            caption = QLabel(name)
            caption.setObjectName("muted")
            r.addWidget(caption, 1)
            r.addWidget(widget)
            pl.addLayout(r)

        def check_row(name: str, box: QCheckBox) -> None:
            r = QHBoxLayout()
            caption = QLabel(name)
            caption.setObjectName("muted")
            r.addWidget(caption, 1)
            r.addWidget(box)
            pl.addLayout(r)

        # ---------- Игра ----------

        self.ram_spin = QSpinBox()
        self.ram_spin.setRange(2, 32)
        self.ram_spin.setSuffix(" ГБ")
        self.ram_spin.setFixedWidth(220)
        self.ram_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)

        section("Игра")
        row("Оперативная память для Minecraft", self.ram_spin)

        # ---------- Лаунчер ----------

        self.poll_spin = QSpinBox()
        self.poll_spin.setRange(10, 300)
        self.poll_spin.setSuffix(" сек")
        self.poll_spin.setFixedWidth(220)
        self.poll_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pulse_spin = QSpinBox()
        self.pulse_spin.setRange(0, 95)
        self.pulse_spin.setSuffix(" %")
        self.pulse_spin.setFixedWidth(220)
        self.pulse_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.auto_update_check = QCheckBox()
        self.integrity_check = QCheckBox()

        section("Лаунчер")

        version_row = QHBoxLayout()
        version_caption = QLabel(f"Версия лаунчера: {remote.LAUNCHER_VERSION}")
        version_caption.setObjectName("muted")
        version_row.addWidget(version_caption)
        version_row.addStretch()
        pl.addLayout(version_row)

        row("Опрашивать статус сервера каждые", self.poll_spin)
        row("Пульс кнопки ИГРАТЬ при заполненности сервера от", self.pulse_spin)
        pl.addSpacing(4)
        check_row("Автообновление лаунчера", self.auto_update_check)
        check_row("Проверять файлы игры при запуске", self.integrity_check)

        pl.addSpacing(8)
        checks_row = QHBoxLayout()
        check_files_btn = QPushButton("Проверить файлы")
        check_files_btn.setObjectName("ghost")
        check_files_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        check_files_btn.setFixedWidth(170)
        check_files_btn.clicked.connect(
            lambda: threading.Thread(target=self._integrity_worker, daemon=True).start())
        check_updates_btn = QPushButton("Проверить обновления")
        check_updates_btn.setObjectName("ghost")
        check_updates_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        check_updates_btn.setFixedWidth(200)
        check_updates_btn.clicked.connect(self._manual_check_updates)
        checks_row.addWidget(check_files_btn)
        checks_row.addWidget(check_updates_btn)
        checks_row.addStretch()
        pl.addLayout(checks_row)

        # ---------- Пути ----------

        self.launcher_path_edit = QLineEdit(BASE_DIR)
        self.launcher_path_edit.setReadOnly(True)
        self.launcher_path_edit.setObjectName("pathEdit")
        self.game_path_edit = QLineEdit(core.game_dir())
        self.game_path_edit.setReadOnly(True)
        self.game_path_edit.setObjectName("pathEdit")

        section("Пути")
        row("Папка лаунчера", self.launcher_path_edit)
        row("Папка Minecraft", self.game_path_edit)

        # ---------- Опасная зона ----------

        danger = QFrame()
        danger.setObjectName("dangerZone")
        dl = QVBoxLayout(danger)
        dl.setContentsMargins(16, 12, 16, 14)
        dl.setSpacing(6)
        danger_title = QLabel("ОПАСНАЯ ЗОНА")
        danger_title.setObjectName("dangerTitle")
        dl.addWidget(danger_title)
        danger_note = QLabel("Удалит лаунчер и все файлы игры с компьютера. Действие необратимо.")
        danger_note.setObjectName("muted")
        danger_note.setWordWrap(True)
        dl.addWidget(danger_note)
        self.uninstall_btn = QPushButton("Удалить Rob World с компьютера")
        self.uninstall_btn.setObjectName("danger")
        self.uninstall_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.uninstall_btn.clicked.connect(self._uninstall)
        dl.addWidget(self.uninstall_btn)
        pl.addSpacing(12)
        pl.addWidget(danger)

        pl.addStretch()

        self.ram_spin.valueChanged.connect(self._save_settings)
        self.poll_spin.valueChanged.connect(self._on_poll_changed)
        self.pulse_spin.valueChanged.connect(self._save_settings)
        self.auto_update_check.toggled.connect(self._save_settings)
        self.integrity_check.toggled.connect(self._save_settings)

        return wrapper

    def _build_console_page(self) -> QWidget:
        wrapper = QWidget()
        wl = QVBoxLayout(wrapper)
        wl.setContentsMargins(36, 24, 36, 28)
        panel = QFrame()
        panel.setObjectName("panel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(20, 16, 20, 16)
        pl.setSpacing(10)
        pl.addWidget(self._header("Журнал"))
        hint = QLabel("Журнал работы лаунчера. Можно выделить текст и скопировать для поддержки.")
        hint.setObjectName("muted")
        pl.addWidget(hint)
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setObjectName("console")
        pl.addWidget(self.console, 1)
        wl.addWidget(panel, 1)
        return wrapper

    def _header(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("h2")
        return label

    # ---------- Анимации ----------

    def _center(self) -> None:
        """Окно по центру экрана (учитывает панель задач)."""
        screen = self.screen().availableGeometry()
        self.move(
            screen.x() + (screen.width() - self.width()) // 2,
            screen.y() + (screen.height() - self.height()) // 2,
        )

    def fade_in(self) -> None:
        """Окно выезжает снизу и плавно проявляется (нативная прозрачность)."""
        start = QPoint(self.x(), self.y() + 40)
        target = self.pos()
        self.move(start)
        self.setWindowOpacity(0.0)

        rise = QPropertyAnimation(self, b"pos", self)
        rise.setDuration(650)
        rise.setStartValue(start)
        rise.setEndValue(target)
        rise.setEasingCurve(QEasingCurve.Type.OutCubic)

        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(650)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)

        group = QParallelAnimationGroup(self)
        group.addAnimation(rise)
        group.addAnimation(fade)
        group.start(QParallelAnimationGroup.DeletionPolicy.DeleteWhenStopped)

        QTimer.singleShot(250, self._animate_entrance)

    def _animate_entrance(self) -> None:
        if self._entrance_done:
            return
        self._entrance_done = True
        self._entrance_anims = []
        delay = 0
        for widget in self._intro_widgets:
            target = widget.pos()
            start = QPoint(target.x(), target.y() + 26)
            widget.move(start)
            anim = QPropertyAnimation(widget, b"pos", widget)
            anim.setDuration(380)
            anim.setStartValue(start)
            anim.setEndValue(target)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._entrance_anims.append(anim)
            QTimer.singleShot(delay, anim.start)
            delay += 80

    def _start_pulse(self) -> None:
        if self._pulse_anim is not None:
            return
        effect = QGraphicsOpacityEffect(self.play_btn)
        effect.setOpacity(1.0)
        self.play_btn.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setStartValue(1.0)
        anim.setKeyValueAt(0.5, 0.45)
        anim.setEndValue(1.0)
        anim.setDuration(1200)
        anim.setLoopCount(-1)
        anim.start()
        self._pulse_anim = anim

    def _stop_pulse(self) -> None:
        if self._pulse_anim is None:
            return
        self._pulse_anim.stop()
        self.play_btn.setGraphicsEffect(None)
        self._pulse_anim = None

    # ---------- Навигация ----------

    def _open_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        target = self.pages.pos()
        start = QPoint(target.x() + 48, target.y())
        self.pages.move(start)
        anim = QPropertyAnimation(self.pages, b"pos", self.pages)
        anim.setDuration(300)
        anim.setStartValue(start)
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(QPropertyAnimation.DeletionPolicy.KeepWhenStopped)
        self._page_anim = anim

    def _open_play(self) -> None:
        self._open_page(0)

    def _open_social(self) -> None:
        """Меню со всеми ссылками проекта."""
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background-color: #1d1420; color: #cfc9de;
                     border: 1px solid rgba(255,255,255,0.12);
                     border-radius: 8px; padding: 6px; }}
            QMenu::item {{ padding: 8px 28px; border-radius: 6px; }}
            QMenu::item:selected {{ background-color: rgba(255, 59, 78, 0.25);
                                    color: white; }}
        """)
        for name in ("Discord", "Telegram", "Wiki", "Сайт"):
            action = menu.addAction(name)
            action.triggered.connect(lambda _=False, n=name: self._open_link(n))
        btn = self.nav_buttons["🌐  Соцсети"]
        menu.exec(btn.mapToGlobal(QPoint(btn.width(), 0)))

    def _open_link(self, name: str) -> None:
        url = LINKS.get(name, "")
        if not url or "твоя" in url or "example" in url:
            QMessageBox.information(
                self, "Контакты",
                "Rob World\n\nСсылки проекта ещё не добавлены —\n"
                "впиши их в словарь LINKS в файле launcher/ui.py",
            )
            return
        QDesktopServices.openUrl(QUrl(url))

    def _mark_active(self, name: str) -> None:
        for title, btn in self.nav_buttons.items():
            btn.setObjectName("navActive" if title == name else "QPushButton")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    # ---------- Ник ----------

    def _on_nick_saved(self) -> None:
        nick = self.nick_input.text().strip()
        self.settings.setValue("nick", nick)

    # ---------- Статус сервера ----------

    def _poll_server_status(self) -> None:
        threading.Thread(target=self._server_worker, daemon=True).start()

    def _server_worker(self) -> None:
        try:
            info = server_status.fetch_status(SERVER_HOST, SERVER_PORT)
            self.bridge.server_status.emit(True, info["online"], info["max"])
        except Exception:
            self.bridge.server_status.emit(False, 0, 0)

    def _on_server_status(self, ok: bool, online: int, maximum: int) -> None:
        if ok:
            self.status_dot.set_state("online")
            self.server_status_label.setText(f"Онлайн: {online}/{maximum}")
            self._log(f"Сервер доступен: {online}/{maximum} игроков")
            threshold = int(self.settings.value(
                "pulse_threshold", self.PULSE_THRESHOLD_DEFAULT))
            if maximum and online / maximum >= threshold / 100:
                self._start_pulse()
            else:
                self._stop_pulse()
        else:
            self.status_dot.set_state("offline")
            self.server_status_label.setText("Сервер недоступен")
            self._log("Сервер недоступен (нет ответа)")
            self._stop_pulse()

    # ---------- Журнал ----------

    def _on_log(self, text: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.console.appendPlainText(f"[{stamp}] {text}")

    def _log(self, text: str) -> None:
        """Лог из любого потока — безопасно через bridge."""
        self.bridge.log.emit(text)

    # ---------- Новости ----------

    def _fetch_news(self) -> None:
        threading.Thread(target=self._news_worker, daemon=True).start()

    def _news_worker(self) -> None:
        try:
            items = remote.fetch_news()
        except Exception:
            self._log("Новости: сервер недоступен, показаны локальные")
            return
        self.bridge.news.emit(items)

    def _on_news(self, items: list) -> None:
        self._populate_news(items)
        self._log(f"Новости обновлены ({len(items)})")

    # ---------- Обновление лаунчера ----------

    def _check_updates(self) -> None:
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self) -> None:
        try:
            info = remote.check_update(remote.LAUNCHER_VERSION)
        except Exception:
            self._log("Проверка обновления не удалась (нет связи)")
            return
        if info:
            if self.settings.value("auto_update", True, type=bool):
                self.bridge.update_found.emit(info)
            else:
                self._log(f"Доступно обновление {info['version']} — "
                          "автообновление отключено в настройках")
        else:
            self._log(f"Обновлений нет (версия {remote.LAUNCHER_VERSION})")

    def _manual_check_updates(self) -> None:
        """Проверка по требованию: диалог всегда показывает результат."""
        self._log("Ручная проверка обновлений...")
        threading.Thread(target=self._manual_update_worker, daemon=True).start()

    def _manual_update_worker(self) -> None:
        try:
            info = remote.fetch_latest()
        except Exception as error:
            self._log(f"Проверка не удалась: {error}")
            self.bridge.update_found.emit(None)
            return

        local = tuple(int(part) for part in remote.LAUNCHER_VERSION.split("."))
        remote_ver = tuple(int(part) for part in str(info.get("version", "0")).split("."))

        if remote_ver > local:
            self.bridge.update_found.emit(info)
        else:
            self._log(f"У тебя последняя версия ({remote.LAUNCHER_VERSION})")
            self.bridge.update_found.emit({"up_to_date": True})

    def _on_update_found(self, info: dict) -> None:
        # 1. Нет связи с сервером
        if info is None:
            QMessageBox.information(
                self, "Проверка обновлений",
                "Не удалось связаться с сервером обновлений.\n"
                "Проверь подключение или попробуй позже.",
            )
            return

        # 2. Версия уже актуальна (ответ ручной проверки)
        if info.get("up_to_date"):
            QMessageBox.information(
                self, "Проверка обновлений",
                f"У тебя последняя версия лаунчера — {remote.LAUNCHER_VERSION}.",
            )
            return

        # 3. Обновление работает только в собранном exe
        self._log(f"Доступно обновление: {info['version']}")
        if not getattr(sys, "frozen", False):
            self._log("Обновление работает только в собранной версии (exe)")
            return

        # 4. Скачиваем через красивое окно обновления
        self._run_update(info)

    def _run_update(self, info: dict) -> None:
        """Открывает окно обновления: скачало → заменило exe → перезапустилось."""
        dialog = UpdateDialog(self, info)
        dialog.start()          # модальное окно, вернётся после завершения
        if dialog.is_cancelled():
            self._log("Обновление отменено игроком")
            return
        if dialog._downloaded_path:
            self._log("Обновление установлено, перезапуск...")
            updater.apply_and_restart(dialog._downloaded_path)

    # ---------- Целостность файлов игры ----------

    def _integrity_worker(self) -> None:
        self._log("Проверка целостности файлов игры...")
        broken = integrity.verify(core.game_dir())
        self.bridge.integrity.emit(broken)

    def _on_integrity(self, broken: list) -> None:
        if not broken:
            self._log("Целостность файлов: всё в порядке")
            return
        self._log(f"Повреждённых или отсутствующих файлов: {len(broken)}")
        names = "\n".join(broken[:10])
        more = f"\n…и ещё {len(broken) - 10}" if len(broken) > 10 else ""
        reply = QMessageBox.question(
            self, "Проверка файлов",
            "Обнаружены повреждённые или отсутствующие файлы игры:\n\n"
            f"{names}{more}\n\nПереустановить их сейчас?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        threading.Thread(target=self._reinstall_worker, daemon=True).start()

    def _reinstall_worker(self) -> None:
        try:
            shutil.rmtree(core.game_dir(), ignore_errors=True)
            self._log("Файлы игры удалены, качаем заново...")
            self._on_status("Переустановка файлов игры...")
            core.install_version({
                "setStatus": lambda s: self.bridge.status.emit(s),
                "setProgress": lambda v: self.bridge.progress.emit(v, self._max),
                "setMax": self._on_max,
            })
            self._log("Файлы игры восстановлены")
        except Exception as error:
            self._log(f"Ошибка переустановки: {error}")

    # ---------- Настройки ----------

    def _load_settings(self) -> None:
        self.nick_input.setText(self.settings.value("nick", ""))
        self.ram_spin.setValue(int(self.settings.value("ram", 4)))
        self.poll_spin.setValue(int(self.settings.value("poll_sec", 60)))
        self.pulse_spin.setValue(int(
            self.settings.value("pulse_threshold", self.PULSE_THRESHOLD_DEFAULT)))
        self.auto_update_check.setChecked(
            self.settings.value("auto_update", True, type=bool))
        self.integrity_check.setChecked(
            self.settings.value("integrity_check", True, type=bool))

    def _save_settings(self) -> None:
        nick = self.nick_input.text().strip()
        self.settings.setValue("nick", nick)
        self.settings.setValue("ram", self.ram_spin.value())
        self.settings.setValue("poll_sec", self.poll_spin.value())
        self.settings.setValue("pulse_threshold", self.pulse_spin.value())
        self.settings.setValue("auto_update", self.auto_update_check.isChecked())
        self.settings.setValue("integrity_check", self.integrity_check.isChecked())

    def _on_poll_changed(self, value: int) -> None:
        self._save_settings()
        self._server_timer.start(max(value, 10) * 1000)
        self._log(f"Опрос сервера теперь каждые {max(value, 10)} сек")

    # ---------- Удаление ----------

    def _uninstall(self) -> None:
        game_dir = core.game_dir()
        reply = QMessageBox.warning(
            self, "Удаление Rob World",
            "Лаунчер и все файлы игры будут удалены с компьютера:\n\n"
            f"Лаунчер: {BASE_DIR}\nИгра: {game_dir}\n\n"
            "Настройки и миры восстановить будет нельзя. Продолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        frozen = getattr(sys, "frozen", False)
        exe_name = os.path.basename(sys.executable) if frozen else ""
        profile = os.environ.get("USERPROFILE", "")
        appdata = os.environ.get("APPDATA", "")
        desktop = os.path.join(profile, "Desktop", f"{APP_NAME}.lnk")
        start_menu = os.path.join(appdata, "Microsoft", "Windows",
                                  "Start Menu", "Programs", f"{APP_NAME}.lnk")

        bat_path = os.path.join(tempfile.gettempdir(), "robworld_uninstall.bat")
        with open(bat_path, "w", encoding="utf-8") as bat:
            bat.write('@echo off\r\n')
            bat.write('timeout /t 2 /nobreak >nul\r\n')
            if frozen:
                bat.write(f'taskkill /f /im "{exe_name}" >nul 2>&1\r\n')
            bat.write(f'rmdir /s /q "{game_dir}" >nul 2>&1\r\n')
            if frozen:
                bat.write(f'rmdir /s /q "{BASE_DIR}" >nul 2>&1\r\n')
            bat.write(f'del /f /q "{desktop}" >nul 2>&1\r\n')
            bat.write(f'del /f /q "{start_menu}" >nul 2>&1\r\n')
            bat.write('reg delete "HKCU\\Software\\RobWorld" /f >nul 2>&1\r\n')
            bat.write('del "%~f0"\r\n')
        subprocess.Popen(
            ["cmd", "/c", bat_path],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

        self.close()
        QApplication.quit()

    # ---------- Проверка Java ----------

    def _check_java(self) -> None:
        major = core.java_major()
        if major is None:
            self.status_label.setText("Java не найдена — установи JDK 21 (Temurin)")
            self._log("Java не найдена — установи JDK 21 (Temurin)")
        elif major < core.REQUIRED_JAVA_MAJOR:
            self.status_label.setText(f"Для 1.21.11 нужна Java 21, найдена Java {major}")
            self._log(f"Найдена Java {major}, требуется 21")
        else:
            self.status_label.setText(f"Java {major} найдена. Готов к запуску")
            self._log(f"Java {major} найдена, всё в порядке")

    # ---------- Слоты сигналов ----------

    def _on_status(self, text: str) -> None:
        self.status_label.setText(text)

    def _on_progress(self, current: int, maximum: int) -> None:
        maximum = max(maximum, 1)
        self._busy_timer.stop()
        self.progress.setRange(0, maximum)
        self.progress.setValue(min(current, maximum))

    def _on_finished(self, ok: bool) -> None:
        self._busy_timer.stop()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.play_btn.setEnabled(True)
        self.play_btn.setText("ИГРАТЬ")
        self._log(f"Игра завершена, код {'0' if ok else 'не 0'}")
        if not ok:
            QMessageBox.warning(
                self, "Краш игры",
                "Minecraft завершился с ошибкой.\n"
                f"Подробности: {core.game_dir()}/logs/latest.log",
            )
        else:
            self.status_label.setText("Игра закрыта")

    # ---------- Запуск ----------

    def play(self) -> None:
        self._save_settings()
        self.play_btn.setEnabled(False)
        self.play_btn.setText("ЗАПУСК...")
        self._log("Запуск игры")
        self._busy_pos = 0
        self.progress.setRange(0, 12)
        self.progress.setValue(0)
        self._busy_timer.start(90)
        threading.Thread(target=self._worker, daemon=True).start()

    def _busy_step(self) -> None:
        self._busy_pos = (self._busy_pos + 1) % 16
        self.progress.setValue(self._busy_pos)

    def _worker(self) -> None:
        nick = self.nick_input.text().strip() or "Player"
        ram = self.ram_spin.value()
        executable = None
        try:
            if not core.is_installed():
                self._on_status("Скачивание Minecraft 1.21.11...")
                self._log("Скачивание Minecraft 1.21.11...")
                core.install_version({
                    "setStatus": lambda s: self.bridge.status.emit(s),
                    "setProgress": lambda v: self.bridge.progress.emit(v, self._max),
                    "setMax": self._on_max,
                })
            self._on_status("Запуск Minecraft...")
            cmd = core.build_command(nick, ram, executable)
            self._on_status("Minecraft запущен")
            self._log("Minecraft запущен")
            code = core.run_game(cmd, core.game_dir())
            self.bridge.finished.emit(code == 0)
        except Exception as error:
            import traceback
            traceback.print_exc()
            self._on_status(f"Ошибка: {error}")
            self._log(f"Ошибка запуска: {error}")
            self.bridge.finished.emit(False)

    def _on_max(self, maximum: int) -> None:
        self._max = max(int(maximum), 1)
        self.bridge.progress.emit(0, self._max)
