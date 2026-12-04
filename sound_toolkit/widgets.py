"""Собственные виджеты."""
from __future__ import annotations

import math

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

from .i18n import tr

DB_MIN = -60.0


class LevelMeter(QtWidgets.QWidget):
    """Индикатор уровня сигнала: шкала в дБ относительно полной шкалы (dBFS)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(26)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self._level = 0.0     # линейный пик, плавно спадающий
        self._hold = 0.0
        self._clip_until = 0.0
        self._active = False
        self._clock = QtCore.QElapsedTimer()
        self._clock.start()

    @staticmethod
    def _to_frac(peak: float) -> float:
        db = 20 * math.log10(max(peak, 1e-6))
        return min(1.0, max(0.0, (db - DB_MIN) / -DB_MIN))

    def set_active(self, active: bool):
        self._active = active
        if not active:
            self._level = self._hold = 0.0
        self.update()

    def push(self, peak: float):
        self._level = max(peak, self._level * 0.82)
        self._hold = max(peak, self._hold * 0.97)
        if peak >= 0.99:
            self._clip_until = self._clock.elapsed() + 1500
        self.update()

    def clipping(self) -> bool:
        return self._clock.elapsed() < self._clip_until

    def paintEvent(self, _event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip = self.clipping()
        p.setPen(QtGui.QPen(QtGui.QColor("#dc2626" if clip else "#cbd5e1"), 1.5 if clip else 1))
        p.setBrush(QtGui.QColor("#e2e8f0"))
        p.drawRoundedRect(r, 6, 6)

        frac = self._to_frac(self._level)
        if frac > 0:
            grad = QtGui.QLinearGradient(r.left(), 0, r.right(), 0)
            grad.setColorAt(0.0, QtGui.QColor("#22c55e"))
            grad.setColorAt(0.75, QtGui.QColor("#22c55e"))
            grad.setColorAt(0.90, QtGui.QColor("#eab308"))
            grad.setColorAt(1.0, QtGui.QColor("#dc2626"))
            fill = QtCore.QRectF(r.left(), r.top(), r.width() * frac, r.height())
            path = QtGui.QPainterPath()
            path.addRoundedRect(r, 6, 6)
            p.save()
            p.setClipPath(path)
            p.fillRect(fill, QtGui.QBrush(grad))
            p.restore()

        # метки шкалы
        p.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 150), 1))
        for db in (-48, -36, -24, -12, -6):
            x = r.left() + r.width() * (db - DB_MIN) / -DB_MIN
            p.drawLine(QtCore.QPointF(x, r.top() + 3), QtCore.QPointF(x, r.bottom() - 3))
        # удержание пика
        if self._hold > 0:
            x = r.left() + r.width() * self._to_frac(self._hold)
            p.setPen(QtGui.QPen(QtGui.QColor("#0f172a"), 2))
            p.drawLine(QtCore.QPointF(x, r.top() + 2), QtCore.QPointF(x, r.bottom() - 2))

        # подпись
        if clip:
            text, color = tr("meter_clip"), "#b91c1c"
        elif not self._active:
            text, color = tr("meter_idle"), "#64748b"
        else:
            db = 20 * math.log10(max(self._level, 1e-6))
            text, color = (f"{db:.0f} dBFS" if self._level > 1e-5 else "-∞ dBFS"), "#0f172a"
        p.setPen(QtGui.QColor(color))
        font = p.font()
        font.setBold(True)
        p.setFont(font)
        p.drawText(r.adjusted(10, 0, -10, 0), Qt.AlignVCenter | Qt.AlignRight, text)
        p.end()
