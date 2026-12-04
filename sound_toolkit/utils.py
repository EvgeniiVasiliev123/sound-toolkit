"""Мелкие вспомогательные функции."""
from __future__ import annotations

import sys
from pathlib import Path

from PyQt5 import QtCore, QtGui


def resource_path(relative: str) -> Path:
    """Путь к ресурсу и в обычном запуске, и внутри собранного PyInstaller-exe."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / relative
    return Path(__file__).resolve().parent.parent / relative


def default_results_dir() -> str:
    docs = QtCore.QStandardPaths.writableLocation(
        QtCore.QStandardPaths.DocumentsLocation) or str(Path.home())
    return str(Path(docs) / "SoundToolkit")


def open_folder(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)
    QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(path))


def format_duration(seconds: float, lang: str = "ru") -> str:
    seconds = int(round(max(0.0, seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if lang == "ru":
        parts = ([f"{h} ч"] if h else []) + ([f"{m} мин"] if m or h else []) + [f"{s} с"]
    else:
        parts = ([f"{h} h"] if h else []) + ([f"{m} min"] if m or h else []) + [f"{s} s"]
    return " ".join(parts)
