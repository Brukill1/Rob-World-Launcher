"""Мост между фоновыми потоками и GUI: сигналы доставляются в поток интерфейса."""
from PyQt6.QtCore import QObject, pyqtSignal


class Bridge(QObject):
    status = pyqtSignal(str)
    progress = pyqtSignal(int, int)
    finished = pyqtSignal(bool)
    server_status = pyqtSignal(bool, int, int)
    news = pyqtSignal(list)
    log = pyqtSignal(str)
    update_found = pyqtSignal(dict)
    update_ready = pyqtSignal()
    integrity = pyqtSignal(list)
