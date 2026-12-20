"""Настройки: карточки-секции, скролл, черновик значений и кнопка Сохранить."""
from __future__ import annotations

import subprocess
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPushButton, QScrollArea,
                             QSlider, QSpinBox, QVBoxLayout, QWidget)

from robworld import config
from robworld.core.paths import exe_dir, install_dir
from robworld.core.settings import Settings
from robworld.launcher.widgets import theme


class SectionCard(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("SettingsCard")
        self.setStyleSheet(f"""
            QFrame#SettingsCard {{
                background: {theme.CARD_BG};
                border: 1px solid rgba(255,255,255,0.05);
                border-radius: 12px;
            }}
        """)
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(18, 14, 18, 16)
        self._lay.setSpacing(10)
        cap = QLabel(title.upper())
        cap.setStyleSheet(f"color: {config.ACCENT}; font-size: 11px;"
                          f"font-weight: 700; letter-spacing: 2px;")
        self._lay.addWidget(cap)

    def add(self, widget: QWidget) -> None:
        self._lay.addWidget(widget)

    def add_layout(self, layout) -> None:
        self._lay.addLayout(layout)


class FieldRow(QWidget):
    def __init__(self, label: str, widget: QWidget, browse=None) -> None:
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(10)
        cap = QLabel(label)
        cap.setStyleSheet(f"color: {theme.DIM}; font-size: 12px; min-width: 150px;")
        h.addWidget(cap)
        h.addWidget(widget, 1)
        if browse is not None:
            btn = QPushButton("ОБЗОР…")
            btn.setObjectName("GhostButton")
            btn.clicked.connect(browse)
            h.addWidget(btn)


class SettingsPage(QWidget):
    settings_saved = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.settings = Settings()
        self._saved_timer = QTimer(self)
        self._saved_timer.setSingleShot(True)
        self._saved_timer.setInterval(1800)
        self._saved_timer.timeout.connect(lambda: self.saved_label.setText(""))

        outer = QVBoxLayout(self)
        outer.setContentsMargins(36, 26, 36, 24)
        outer.setSpacing(14)

        # заголовок (кнопка живёт в нижней панели страницы)
        head = QWidget()
        h = QHBoxLayout(head)
        h.setContentsMargins(0, 0, 0, 0)
        title = QLabel("НАСТРОЙКИ")
        title.setStyleSheet(f"color: {theme.TEXT}; font-size: 26px;"
                            f"font-weight: 800; letter-spacing: 4px;")
        h.addWidget(title)
        h.addStretch(1)
        outer.addWidget(head)

        # скролл
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(14)

        # --- оперативная память ---
        ram_card = SectionCard("Оперативная память")
        ram_row = QHBoxLayout()
        ram_min = QLabel("2 ГБ")
        ram_min.setStyleSheet(f"color: {theme.MUTE}; font-size: 12px;")
        ram_row.addWidget(ram_min)
        self.ram = QSlider(Qt.Orientation.Horizontal)
        self.ram.setRange(2, 16)
        self.ram.setValue(self.settings.ram_gb())
        self.ram_label = QLabel(f"{self.settings.ram_gb()} ГБ")
        self.ram_label.setStyleSheet(f"color: {theme.TEXT}; font-weight: 700;"
                                     f"min-width: 52px;")
        self.ram.valueChanged.connect(
            lambda v: self.ram_label.setText(f"{v} ГБ"))
        ram_row.addWidget(self.ram, 1)
        ram_max = QLabel("16 ГБ")
        ram_max.setStyleSheet(f"color: {theme.MUTE}; font-size: 12px;")
        ram_row.addWidget(ram_max)
        ram_row.addWidget(self.ram_label)
        ram_card.add_layout(ram_row)
        lay.addWidget(ram_card)

        # --- пути ---
        paths_card = SectionCard("Пути")
        self.game_edit = QLineEdit(self.settings.game_dir())
        self.game_edit.setPlaceholderText(str(Path.home() / ".minecraft"))
        paths_card.add(FieldRow("Папка игры", self.game_edit, self._pick_game))
        install_path = QLabel(str(install_dir()))
        install_path.setStyleSheet(f"color: {theme.MUTE}; font-size: 12px;")
        install_path.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        paths_card.add(FieldRow("Путь установки", install_path, None))
        lay.addWidget(paths_card)

        # --- аккаунт ---
        acc_card = SectionCard("Аккаунт")
        self.nick_edit = QLineEdit(self.settings.nickname())
        acc_card.add(FieldRow("Никнейм", self.nick_edit, None))
        hint = QLabel("Ник отображается слева снизу в сайдбаре после сохранения.")
        hint.setStyleSheet(f"color: {theme.MUTE}; font-size: 11px;")
        acc_card.add(hint)
        lay.addWidget(acc_card)

        # --- обновления ---
        upd_card = SectionCard("Обновления")
        self.auto = QCheckBox("Автообновление")
        self.auto.setChecked(self.settings.auto_update())
        upd_card.add(self.auto)
        poll_row = QHBoxLayout()
        poll_cap = QLabel("Проверять обновления раз в")
        poll_cap.setStyleSheet(f"color: {theme.DIM}; font-size: 12px;")
        poll_row.addWidget(poll_cap)
        self.poll = QSpinBox()
        self.poll.setRange(1, 720)
        self.poll.setValue(self.settings.poll_minutes())
        self.poll.setSuffix(" мин")
        poll_row.addWidget(self.poll)
        poll_row.addStretch(1)
        upd_card.add_layout(poll_row)
        lay.addWidget(upd_card)

        # --- кнопка запуска ---
        pulse_card = SectionCard("Кнопка запуска")
        pulse_row = QHBoxLayout()
        pulse_cap = QLabel("Порог пульсации (игроков онлайн):")
        pulse_cap.setStyleSheet(f"color: {theme.DIM}; font-size: 12px;")
        pulse_row.addWidget(pulse_cap)
        self.pulse = QSpinBox()
        self.pulse.setRange(0, 1000)
        self.pulse.setValue(self.settings.pulse_threshold())
        pulse_row.addWidget(self.pulse)
        pulse_row.addStretch(1)
        pulse_card.add_layout(pulse_row)
        lay.addWidget(pulse_card)

        # --- опасная зона ---
        danger = QFrame()
        danger.setObjectName("DangerCard")
        danger.setStyleSheet(
            f"QFrame#DangerCard {{ background: rgba(255,59,78,0.08);"
            f"border: 1px solid rgba(255,59,78,0.45); border-radius: 12px; }}")
        dlay = QHBoxLayout(danger)
        dlay.setContentsMargins(18, 12, 12, 12)
        dtext = QLabel("Удаление лаунчера сотрёт его файлы с диска.\n"
                       "Это действие нельзя отменить.")
        dtext.setStyleSheet("color: #ffb3ba; font-size: 12px; border: none;")
        dlay.addWidget(dtext, 1)
        del_btn = QPushButton("УДАЛИТЬ ЛАУНЧЕР")
        del_btn.setStyleSheet(
            f"background: {config.ACCENT}; color: white; font-weight: 700;"
            f"border: none; border-radius: 8px; padding: 8px 16px;"
            f"letter-spacing: 1px; font-size: 11px;")
        del_btn.clicked.connect(self._confirm_delete)
        dlay.addWidget(del_btn)
        lay.addWidget(danger)

        lay.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        # --- нижняя панель: статус сохранения + кнопка ---
        bottom = QWidget()
        b = QHBoxLayout(bottom)
        b.setContentsMargins(0, 6, 0, 0)
        self.saved_label = QLabel("")
        self.saved_label.setStyleSheet(f"color: {theme.GREEN}; font-size: 12px;")
        b.addWidget(self.saved_label)
        b.addStretch(1)
        save_btn = QPushButton("СОХРАНИТЬ")
        save_btn.setStyleSheet(
            f"background: {config.ACCENT}; color: #ffffff; font-weight: 700;"
            f"border: none; border-radius: 8px; padding: 10px 28px;"
            f"letter-spacing: 1px; font-size: 12px;")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self._apply)
        b.addWidget(save_btn)
        outer.addWidget(bottom)

    # --- применение черновика ---------------------------------------------
    def _apply(self) -> None:
        s = self.settings
        s.set_ram_gb(self.ram.value())
        s.set_game_dir(self.game_edit.text().strip())
        s.set_nickname(self.nick_edit.text().strip() or "Player")
        s.set_auto_update(self.auto.isChecked())
        s.set_poll_minutes(self.poll.value())
        s.set_pulse_threshold(self.pulse.value())
        self.saved_label.setText("Сохранено \u2713")
        self._saved_timer.start()
        self.settings_saved.emit()

    def _pick_game(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Папка игры",
                                                self.game_edit.text()
                                                or str(Path.home()))
        if path:
            self.game_edit.setText(path)

    # --- удаление -----------------------------------------------------------
    def _confirm_delete(self) -> None:
        ret = QMessageBox.warning(
            self, "Удаление лаунчера",
            "Точно удалить Rob World с этого компьютера?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if ret != QMessageBox.StandardButton.Yes:
            return
        target = install_dir()
        here = exe_dir()
        script = here / "_uninstall.bat"
        cmd = (f"@echo off\r\n"
               f"timeout /t 2 /nobreak >nul\r\n"
               f"rmdir /s /q \"{target}\"\r\n"
               f"del \"{script}\"\r\n")
        try:
            script.write_text(cmd, encoding="cp866")
            subprocess.Popen(["cmd", "/c", str(script)], cwd=str(here),
                             creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            pass
        self.settings.set_install_dir("")
        from PyQt6.QtWidgets import QApplication
        QApplication.instance().quit()
