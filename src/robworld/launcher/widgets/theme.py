"""Палитра и STYLESHEET лаунчера. Стиль: тёмный графит + розовый акцент."""
from robworld import config

BG = "#0d0d12"
SIDEBAR_BG = "#09090d"
CARD_BG = "#17171d"
CARD_HOVER = "#1d1d24"
BTN_GREY = "#26262e"
BTN_GREY_HOVER = "#34343d"
TEXT = "#f5f3f7"
DIM = "#a9a4b3"
MUTE = "#6f6a7a"
GREEN = "#3ddc7a"

STYLESHEET = f"""
* {{
    font-family: "Segoe UI";
    color: {TEXT};
    outline: none;
}}
QWidget {{ background: transparent; }}
QLabel {{ background: transparent; }}

QPushButton {{
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: 700;
    letter-spacing: 1px;
}}

QPushButton#CardButton {{
    background: {BTN_GREY};
    color: {TEXT};
    font-size: 12px;
    padding: 8px 0px;
}}
QPushButton#CardButton:hover {{ background: {BTN_GREY_HOVER}; }}

QPushButton#GhostButton {{
    background: transparent;
    border: 1px solid rgba(255,255,255,0.14);
    color: {DIM};
    border-radius: 8px;
    font-size: 11px;
}}
QPushButton#GhostButton:hover {{ color: {TEXT}; border-color: rgba(255,255,255,0.30); }}

QPushButton#WinButton {{
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 3px 10px;
    color: {MUTE};
    font-size: 12px;
    letter-spacing: 0px;
}}
QPushButton#WinButton:hover {{ background: rgba(255,255,255,0.08); color: {TEXT}; }}
QPushButton#WinButton#CloseBtn:hover {{ background: {config.ACCENT}; color: #ffffff; }}

QLineEdit {{
    background: {CARD_BG};
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 8px;
    padding: 7px 10px;
    color: {TEXT};
    font-size: 12px;
}}
QLineEdit:focus {{ border-color: {config.ACCENT}; }}

QCheckBox {{ spacing: 8px; font-size: 12px; color: {DIM}; }}
QCheckBox::indicator {{
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid rgba(255,255,255,0.22);
    background: {CARD_BG};
}}
QCheckBox::indicator:checked {{ background: {config.ACCENT}; border-color: {config.ACCENT}; }}

QComboBox {{
    background: {CARD_BG};
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 12px;
}}
QComboBox QAbstractItemView {{
    background: {CARD_BG};
    selection-background-color: {config.ACCENT};
    color: {TEXT};
}}

QSpinBox {{
    background: {CARD_BG};
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 12px;
    color: {TEXT};
}}

QSlider::groove:horizontal {{ height: 5px; border-radius: 2px; background: {BTN_GREY}; }}
QSlider::sub-page:horizontal {{ background: {config.ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    width: 14px; height: 14px; margin: -5px 0;
    border-radius: 7px; background: #ffffff;
}}

QProgressBar {{
    background: {BTN_GREY};
    border: none; border-radius: 4px; height: 8px; text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background: {config.ACCENT}; border-radius: 4px; }}

QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: transparent; width: 7px; margin: 2px; }}
QScrollBar::handle:vertical {{
    background: rgba(255,255,255,0.18); border-radius: 3px; min-height: 30px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
"""
