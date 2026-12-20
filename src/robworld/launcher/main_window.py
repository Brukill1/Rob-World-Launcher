"""Каркас лаунчера: сайдбар + стек страниц, фон, кнопки окна, оверлей загрузки."""
from __future__ import annotations

from PyQt6.QtCore import (QAbstractAnimation, QEasingCurve, QPropertyAnimation,
                          QRectF, Qt)
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap, QRegion
from PyQt6.QtWidgets import (QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                             QPushButton, QStackedWidget, QWidget)

from robworld import config
from robworld.core import logging as core_log
from robworld.core.paths import resource_path
from robworld.launcher.boot_overlay import BootOverlay
from robworld.launcher.pages.home_page import HomePage
from robworld.launcher.pages.news_page import NewsPage
from robworld.launcher.pages.settings_page import SettingsPage
from robworld.launcher.pages.social_page import SocialPage
from robworld.launcher.widgets import theme
from robworld.launcher.widgets.sidebar import Sidebar

PAGES = ("home", "news", "social", "settings")


class LauncherWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{config.APP_NAME} v{config.APP_VERSION}")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowMinimizeButtonHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(1000, 640)
        self.resize(1100, 700)
        self.setStyleSheet(theme.STYLESHEET)

        self._bg = QPixmap(str(resource_path("backgrounds/background.png")))
        self._drag: tuple | None = None
        self._switch_anim: QPropertyAnimation | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = Sidebar()
        root.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        self.home_page = HomePage()
        self.news_page = NewsPage()
        self.social_page = SocialPage()
        self.settings_page = SettingsPage()
        for page in (self.home_page, self.news_page, self.social_page,
                     self.settings_page):
            self.stack.addWidget(page)

        # кнопки окна поверх контента
        controls = QWidget(self)
        c_lay = QHBoxLayout(controls)
        c_lay.setContentsMargins(0, 0, 0, 0)
        c_lay.setSpacing(4)
        self.version_label = QLabel(f"v{config.APP_VERSION}")
        self.version_label.setStyleSheet(
            f"color: {theme.MUTE}; font-size: 11px; margin-right: 10px;")
        c_lay.addWidget(self.version_label)
        btn_min = QPushButton("\u2013")
        btn_min.setObjectName("WinButton")
        btn_min.setFixedSize(34, 28)
        btn_min.clicked.connect(self.showMinimized)
        c_lay.addWidget(btn_min)
        btn_close = QPushButton("\u2715")
        btn_close.setObjectName("CloseBtn")
        btn_close.setFixedSize(34, 28)
        btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none;"
            f"border-radius: 6px; padding: 3px 10px; color: {theme.MUTE};"
            f"font-size: 12px; }}"
            f"QPushButton:hover {{ background: {config.ACCENT}; color: #ffffff; }}")
        btn_close.clicked.connect(self.close)
        c_lay.addWidget(btn_close)
        controls.adjustSize()
        self._controls = controls

        self.overlay = BootOverlay(self)
        self.overlay.hide()

        # сигналы
        self.sidebar.navigate.connect(self.navigate)
        self.sidebar.support_requested.connect(self._open_support)
        self.home_page.play_requested.connect(self._start_game)
        self.settings_page.settings_saved.connect(self._on_settings_saved)

        self._workers: list = []
        self._boot_sequence()

    # --- фон окна ---------------------------------------------------------
    def paintEvent(self, e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), config.CORNER_RADIUS,
                            config.CORNER_RADIUS)
        p.setClipPath(path)
        p.fillRect(self.rect(), QColor(theme.BG))
        if not self._bg.isNull():
            scaled = self._bg.scaled(
                self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width() - scaled.width()) // 2,
                         (self.height() - scaled.height()) // 2, scaled)
        g = QLinearGradient(0, 0, self.width(), 0)
        g.setColorAt(0.0, QColor(10, 6, 14, 235))
        g.setColorAt(1.0, QColor(10, 6, 14, 60))
        p.fillRect(self.rect(), g)
        p.end()

    # --- перетаскивание окна ---------------------------------------------
    def mousePressEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        if self._drag is not None and e.buttons() & Qt.MouseButton.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        self._drag = None

    # --- маска и геометрия -------------------------------------------------
    def _apply_mask(self) -> None:
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), config.CORNER_RADIUS,
                            config.CORNER_RADIUS)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self._apply_mask()
        self._controls.move(self.width() - self._controls.width() - 18, 12)
        if self.overlay is not None:
            self.overlay.setGeometry(self.rect())

    # --- навигация с анимацией ---------------------------------------------
    def navigate(self, key: str) -> None:
        if key not in PAGES:
            return
        page = [self.home_page, self.news_page, self.social_page,
                self.settings_page][PAGES.index(key)]
        self.stack.setCurrentWidget(page)
        self.sidebar.set_active(key)
        self._fade_in(page)
        if key == "home":
            self.home_page.refresh_nickname()

    def _fade_in(self, page: QWidget) -> None:
        old = page.graphicsEffect()
        if old is not None:
            old.deleteLater()
        effect = QGraphicsOpacityEffect(page)
        effect.setOpacity(0.0)
        page.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(220)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(lambda: page.setGraphicsEffect(None))
        anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
        self._switch_anim = anim

    def _open_support(self) -> None:
        import webbrowser
        webbrowser.open(config.SUPPORT_URL)

    def _on_settings_saved(self) -> None:
        self.sidebar.refresh_account()
        self.home_page.refresh_nickname()

    # --- кнопка ИГРАТЬ ---------------------------------------------------------
    def _start_game(self) -> None:
        from robworld.services import minecraft
        minecraft.launch_in_thread(self, self.settings_page.settings,
                                   lambda s: core_log.append(f"launcher: {s}"),
                                   self._on_launch_error)

    def _on_launch_error(self, text: str) -> None:
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.critical(self, config.APP_NAME, f"Не удалось запустить игру:\n{text}")

    # --- стартовая последовательность --------------------------------------------
    def _boot_sequence(self) -> None:
        self.overlay.setGeometry(self.rect())
        self.overlay.start()
        self.overlay.set_progress(10, "проверка целостности…")
        self.home_page.set_progress(10, "проверка целостности клиента…")
        self._integrity = IntegrityWorker(self.settings_page.settings)
        self._integrity.result.connect(self._on_integrity)
        self._integrity.start()
        self._workers.append(self._integrity)

    def _on_integrity(self, ok: bool, problems: list) -> None:
        for line in problems[:5]:
            core_log.append(f"integrity: {line}")
        self.overlay.set_progress(45, "подготовка Fabric…")
        self.home_page.set_progress(45, "подготовка Fabric-клиента…")
        from robworld.services.fabric_setup import FabricWorker
        self._fabric = FabricWorker(self.settings_page.settings)
        self._fabric.done.connect(self._on_fabric)
        self._fabric.start()
        self._workers.append(self._fabric)

    def _on_fabric(self, version_name: str) -> None:
        self.overlay.set_progress(70, f"клиент: {version_name}")
        self.home_page.set_progress(70, f"клиент: {version_name}")
        if self.settings_page.settings.auto_update():
            self.overlay.set_progress(80, "проверка обновлений…")
            self.home_page.set_progress(80, "проверка обновлений…")
            self._checker = UpdateChecker()
            self._checker.available.connect(self._on_update_available)
            self._checker.start()
            self._workers.append(self._checker)
        self.overlay.set_progress(100, "готово")
        self.overlay.finish()
        self.home_page.set_ready()
        self.sidebar.refresh_account()

    def _on_update_available(self, version: str, url: str) -> None:
        from robworld.launcher.widgets.update_dialog import UpdateDialog
        from robworld.services.updater import fetch_update_info
        info = fetch_update_info() or {}
        dlg = UpdateDialog(version, url, str(info.get("notes", "")),
                           parent=self)
        dlg.exec()


from robworld.services.integrity import IntegrityWorker  # noqa: E402
from robworld.services.updater import UpdateChecker  # noqa: E402
