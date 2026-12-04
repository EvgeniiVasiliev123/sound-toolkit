"""Встроенный график с красивым оформлением, панелью масштаба и сохранением."""
from __future__ import annotations

import csv
import datetime
import io

import matplotlib as mpl
mpl.use("Qt5Agg")
import numpy as np
from cycler import cycler
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PyQt5 import QtCore, QtGui, QtWidgets

from . import dsp
from .i18n import tr

PALETTE = ["#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed",
           "#0891b2", "#db2777", "#4b5563"]
REFERENCE_COLOR = "#64748b"

mpl.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.prop_cycle": cycler(color=PALETTE),
    "axes.facecolor": "white",
    "axes.edgecolor": "#94a3b8",
    "axes.linewidth": 1.0,
    "axes.labelcolor": "#1e293b",
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlecolor": "#0f172a",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#cbd5e1",
    "grid.alpha": 0.55,
    "grid.linewidth": 0.8,
    "xtick.color": "#475569",
    "ytick.color": "#475569",
    "xtick.direction": "out",
    "ytick.direction": "out",
    "lines.linewidth": 1.7,
    "lines.markersize": 5,
    "legend.frameon": True,
    "legend.framealpha": 0.92,
    "legend.edgecolor": "#e2e8f0",
    "legend.fontsize": 9.5,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 300,
    "figure.titlesize": 13,
    "figure.titleweight": "bold",
})

MAX_DRAW_POINTS = 8000


class _Toolbar(NavigationToolbar2QT):
    toolitems = [t for t in NavigationToolbar2QT.toolitems if t[0] in ("Home", "Pan", "Zoom")]


class PlotWidget(QtWidgets.QWidget):
    message = QtCore.pyqtSignal(str)

    def __init__(self, parent=None, name_prefix="plot"):
        super().__init__(parent)
        self.name_prefix = name_prefix
        self.start_dir = ""
        self._curves = []         # [{line, x, y, ...}] — полные данные для прореживания и CSV
        self._axes = []
        self._has_data = False

        self.figure = Figure(figsize=(8, 5), dpi=100, layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumSize(420, 300)
        self.toolbar = _Toolbar(self.canvas, self)
        self._tb_actions = {a.text(): a for a in self.toolbar.actions() if a.text()}

        self.btn_png = QtWidgets.QPushButton()
        self.btn_as = QtWidgets.QPushButton()
        self.btn_copy = QtWidgets.QPushButton()
        self.btn_csv = QtWidgets.QPushButton()
        self.btn_png.setObjectName("primary")
        self.btn_png.clicked.connect(self.save_png)
        self.btn_as.clicked.connect(self.save_as)
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        self.btn_csv.clicked.connect(self.export_csv)

        bar = QtWidgets.QHBoxLayout()
        bar.addWidget(self.toolbar)
        bar.addStretch(1)
        for b in (self.btn_png, self.btn_as, self.btn_copy, self.btn_csv):
            bar.addWidget(b)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addLayout(bar)
        lay.addWidget(self.canvas, 1)

        self._lod_timer = QtCore.QTimer(self)
        self._lod_timer.setSingleShot(True)
        self._lod_timer.setInterval(60)
        self._lod_timer.timeout.connect(self._apply_lod)

        self.retranslate()
        self.show_placeholder("")

    # ---- язык -----------------------------------------------------------
    def retranslate(self):
        self.btn_png.setText(tr("plot_save_png"))
        self.btn_png.setToolTip(tr("tip_plot_save_png"))
        self.btn_as.setText(tr("plot_save_as"))
        self.btn_as.setToolTip(tr("tip_plot_save_as"))
        self.btn_copy.setText(tr("plot_copy"))
        self.btn_copy.setToolTip(tr("tip_plot_copy"))
        self.btn_csv.setText(tr("plot_csv"))
        self.btn_csv.setToolTip(tr("tip_plot_csv"))
        for key, action in self._tb_actions.items():
            action.setToolTip(tr("tb_" + key.lower()))

    # ---- рисование ------------------------------------------------------
    def show_placeholder(self, text: str):
        self.figure.clear()
        self._curves, self._axes, self._has_data = [], [], False
        ax = self.figure.add_subplot(111)
        ax.set_axis_off()
        ax.text(0.5, 0.5, text, ha="center", va="center", color="#94a3b8",
                fontsize=12, wrap=True, transform=ax.transAxes)
        self.canvas.draw_idle()
        for b in (self.btn_png, self.btn_as, self.btn_copy, self.btn_csv):
            b.setEnabled(False)

    def render(self, panels, xlabel, xlim=None, xscale="linear", x_div=1.0, title=None):
        """panels: [{'title','ylabel','hline','curves':[{x,y,label,color,style,marker,lw}]}]."""
        self.figure.clear()
        self._curves = []
        axes = self.figure.subplots(len(panels), 1, sharex=True, squeeze=False)[:, 0]
        self._axes = list(axes)
        for ax, panel in zip(axes, panels):
            for c in panel["curves"]:
                x_hz = np.asarray(c["x"], dtype=float)
                y = np.asarray(c["y"], dtype=float)
                if xscale == "log":
                    keep = x_hz > 0
                    x_hz, y = x_hz[keep], y[keep]
                x = x_hz / x_div
                (line,) = ax.plot([], [], color=c.get("color"), linestyle=c.get("style", "-"),
                                  marker=c.get("marker"), linewidth=c.get("lw", 1.7),
                                  label=c.get("label"))
                self._curves.append({"line": line, "x": x, "y": y, "x_hz": x_hz,
                                     "label": c.get("label", ""), "panel": panel.get("title", ""),
                                     "ax": ax})
            if panel.get("hline") is not None:
                ax.axhline(panel["hline"], color="#0f172a", linestyle="--", linewidth=1.0, zorder=1)
            ax.set_ylabel(panel["ylabel"])
            if panel.get("title"):
                ax.set_title(panel["title"], loc="left")
            if xscale == "log":
                ax.set_xscale("log")
            handles, labels = ax.get_legend_handles_labels()
            if handles:
                ax.legend(loc="best")
        axes[-1].set_xlabel(xlabel)
        if title:
            self.figure.suptitle(title)

        lo = hi = None
        if xlim is not None:
            lo, hi = xlim[0] / x_div, xlim[1] / x_div
            if xscale == "log" and lo <= 0:
                lo = None
        # линии — с начальным прореживанием для видимого диапазона
        for c in self._curves:
            xd, yd = self._visible(c, lo, hi)
            c["line"].set_data(xd, yd)
        for ax in axes:
            ax.relim()
            ax.autoscale_view()
        if lo is not None and hi is not None and hi > lo:
            axes[0].set_xlim(lo, hi)
        axes[0].callbacks.connect("xlim_changed", lambda _ax: self._lod_timer.start())
        self._has_data = bool(self._curves)
        for b in (self.btn_png, self.btn_as, self.btn_copy, self.btn_csv):
            b.setEnabled(self._has_data)
        self.canvas.draw_idle()

    @staticmethod
    def _visible(curve, lo, hi):
        x, y = curve["x"], curve["y"]
        if len(x) == 0:
            return x, y
        if lo is not None and hi is not None:
            i0 = max(int(np.searchsorted(x, lo)) - 1, 0)
            i1 = min(int(np.searchsorted(x, hi)) + 1, len(x))
            x, y = x[i0:i1], y[i0:i1]
        return dsp.decimate_minmax(x, y, MAX_DRAW_POINTS)

    def _apply_lod(self):
        if not self._axes or not self._curves:
            return
        lo, hi = self._axes[0].get_xlim()
        for c in self._curves:
            xd, yd = self._visible(c, lo, hi)
            c["line"].set_data(xd, yd)
        self.canvas.draw_idle()

    # ---- сохранение -----------------------------------------------------
    def _default_name(self, ext: str) -> str:
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{self.name_prefix}_{stamp}.{ext}"

    def _ask_path(self, ext: str, filters: str):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("plot_save_dialog"),
            str(QtCore.QDir(self.start_dir or ".").filePath(self._default_name(ext))), filters)
        if path:
            self.start_dir = str(QtCore.QFileInfo(path).absolutePath())
        return path

    def _save_figure(self, path: str):
        try:
            self._apply_lod()
            self.figure.savefig(path, dpi=300)
            self.message.emit(tr("plot_saved", path=path))
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr("err_save_plot", detail=str(exc)))

    def save_png(self):
        path = self._ask_path("png", "PNG (*.png)")
        if path:
            self._save_figure(path if path.lower().endswith(".png") else path + ".png")

    def save_as(self):
        path = self._ask_path("svg", "SVG (*.svg);;PDF (*.pdf);;PNG (*.png);;JPEG (*.jpg)")
        if path:
            self._save_figure(path)

    def copy_to_clipboard(self):
        buf = io.BytesIO()
        self.figure.savefig(buf, format="png", dpi=200)
        image = QtGui.QImage.fromData(buf.getvalue(), "PNG")
        QtWidgets.QApplication.clipboard().setImage(image)
        self.message.emit(tr("plot_copied"))

    def export_csv(self):
        path = self._ask_path("csv", "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow([tr("csv_panel"), tr("csv_curve"), tr("csv_freq"), tr("csv_value")])
                for c in self._curves:
                    for xv, yv in zip(c["x_hz"], c["y"]):
                        w.writerow([c["panel"], c["label"], repr(float(xv)), repr(float(yv))])
            self.message.emit(tr("plot_saved", path=path))
        except OSError as exc:
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr("err_save_plot", detail=str(exc)))
