"""Точка входа приложения."""
from __future__ import annotations

import sys


def main():
    from PyQt5 import QtCore, QtGui, QtWidgets

    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    if sys.platform == "win32":  # своя иконка в панели задач, а не иконка Python
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SoundToolkit.App")
        except Exception:
            pass

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("Sound Toolkit")
    app.setOrganizationName("SoundToolkit")

    from . import theme, utils
    from .mainwindow import MainWindow
    from .settings import Store

    app.setStyle("Fusion")
    app.setPalette(theme.light_palette())
    app.setStyleSheet(theme.STYLESHEET)
    icon = utils.resource_path("assets/icon.png")
    if icon.exists():
        app.setWindowIcon(QtGui.QIcon(str(icon)))

    window = MainWindow(Store())
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
