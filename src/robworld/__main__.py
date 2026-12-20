"""RobWorld — точка входа: установлен? лаунчер : установщик."""
from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    from robworld.installer import controller

    if controller.is_installed():
        from robworld.launcher.main_window import LauncherWindow
        win = LauncherWindow()
    else:
        from robworld.installer.main import InstallerWindow
        win = InstallerWindow()

    win.show()
    sys.exit(app.exec())



if __name__ == "__main__":
    main()
