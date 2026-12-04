"""Запоминание настроек между запусками (INI-файл в профиле пользователя)."""
from __future__ import annotations

from PyQt5 import QtCore


class Store:
    def __init__(self):
        self._q = QtCore.QSettings(QtCore.QSettings.IniFormat, QtCore.QSettings.UserScope,
                                   "SoundToolkit", "SoundToolkit")

    def get(self, key, default=None):
        value = self._q.value(key)
        return default if value is None else value

    def set(self, key, value):
        self._q.setValue(key, value)

    def sync(self):
        self._q.sync()
