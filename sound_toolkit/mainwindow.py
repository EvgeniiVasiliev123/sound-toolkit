"""Главное окно: вкладки «Измерение» и «Анализ»."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

from . import REPO_URL, __version__, audio, dsp, results, utils
from .dsp import Measurement, ToolkitError
from .i18n import LANGS, current_language, set_language, tr
from .plotting import PALETTE, REFERENCE_COLOR, PlotWidget
from .widgets import LevelMeter

TYPES = [("sin", "type_sin"), ("chirp", "type_chirp"), ("sweep", "type_sweep")]
MODES = [("spectrum", "mode_spectrum"), ("tl", "mode_tl"), ("both", "mode_both")]


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, store):
        super().__init__()
        self.store = store
        set_language(str(store.get("lang", "")) or self._system_language())
        self._tr_items = []
        self.worker = None
        self.monitor = None
        self.reference = None
        self._color_i = 0
        self._last_preview = None
        self._status_state = ("idle", {})
        self.results_dir = str(store.get("results_dir", utils.default_results_dir()))
        self.setAcceptDrops(True)
        self.resize(1280, 800)
        self.setMinimumSize(1020, 660)

        self._mon_timer = QtCore.QTimer(self)
        self._mon_timer.setInterval(50)
        self._mon_timer.timeout.connect(self._poll_monitor)
        self._render_timer = QtCore.QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(120)
        self._render_timer.timeout.connect(self.render_analysis)

        self._build_menu()
        self._build_ui()
        self._load_settings()
        self.retranslate()
        self.refresh_devices()
        self.validate()
        self.schedule_render()


    # ------------------------------------------------------------------ utils
    @staticmethod
    def _system_language() -> str:
        return "ru" if QtCore.QLocale.system().language() == QtCore.QLocale.Russian else "en"

    def _reg(self, fn, key):
        """Регистрирует строку интерфейса, которая переводится при смене языка."""
        self._tr_items.append((fn, key))
        fn(tr(key))

    def _tip(self, widget, key):
        self._reg(widget.setToolTip, key)

    def _label(self, key, tip=None, name=None):
        lab = QtWidgets.QLabel()
        self._reg(lab.setText, key)
        if tip:
            self._tip(lab, tip)
        if name:
            lab.setObjectName(name)
        return lab

    def _button(self, key, tip=None, slot=None, name=None):
        btn = QtWidgets.QPushButton()
        self._reg(btn.setText, key)
        if tip:
            self._tip(btn, tip)
        if slot:
            btn.clicked.connect(slot)
        if name:
            btn.setObjectName(name)
        return btn

    def _group(self, key):
        box = QtWidgets.QGroupBox()
        self._reg(box.setTitle, key)
        return box

    def _dspin(self, lo, hi, val, dec=1, step=1.0, unit=None, tip=None):
        sp = QtWidgets.QDoubleSpinBox()
        sp.setRange(lo, hi)
        sp.setDecimals(dec)
        sp.setSingleStep(step)
        sp.setValue(val)
        sp.setKeyboardTracking(False)
        sp.setGroupSeparatorShown(True)
        if unit:
            self._reg(lambda t, s=sp: s.setSuffix(" " + t), unit)
        if tip:
            self._tip(sp, tip)
        return sp

    def _ispin(self, lo, hi, val, step=1, unit=None, tip=None):
        sp = QtWidgets.QSpinBox()
        sp.setRange(lo, hi)
        sp.setSingleStep(step)
        sp.setValue(val)
        sp.setKeyboardTracking(False)
        sp.setGroupSeparatorShown(True)
        if unit:
            self._reg(lambda t, s=sp: s.setSuffix(" " + t), unit)
        if tip:
            self._tip(sp, tip)
        return sp

    @staticmethod
    def _scroll(panel):
        panel.setObjectName("panel")
        area = QtWidgets.QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(panel)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setFixedWidth(panel.sizeHint().width() + 22)
        return area

    # ------------------------------------------------------------------- menu
    def _build_menu(self):
        bar = self.menuBar()
        self.m_file = bar.addMenu("")
        self.a_open = self.m_file.addAction("")
        self.a_open.triggered.connect(self.add_files)
        self.a_folder = self.m_file.addAction("")
        self.a_folder.triggered.connect(lambda: utils.open_folder(self.results_dir))
        self.m_file.addSeparator()
        self.a_quit = self.m_file.addAction("")
        self.a_quit.triggered.connect(self.close)

        self.m_lang = bar.addMenu("")
        group = QtWidgets.QActionGroup(self)
        self._lang_actions = {}
        for code, title in LANGS.items():
            act = self.m_lang.addAction(title)
            act.setCheckable(True)
            act.setActionGroup(group)
            act.setChecked(code == current_language())
            act.triggered.connect(lambda _c, c=code: self.change_language(c))
            self._lang_actions[code] = act

        self.m_help = bar.addMenu("")
        self.a_guide = self.m_help.addAction("")
        self.a_guide.triggered.connect(self.show_guide)
        self.a_about = self.m_help.addAction("")
        self.a_about.triggered.connect(self.show_about)

    # --------------------------------------------------------------------- UI
    def _build_ui(self):
        self.tabs = QtWidgets.QTabWidget()
        self.tabs.tabBar().setElideMode(Qt.ElideNone)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.addTab(self._build_measure_tab(), "")
        self.tabs.addTab(self._build_analysis_tab(), "")
        self.setCentralWidget(self.tabs)
        self.statusBar()

    # ---- вкладка «Измерение»
    def _build_measure_tab(self):
        panel = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(panel)
        v.setContentsMargins(4, 8, 4, 8)
        v.setSpacing(6)

        # устройства
        g = self._group("grp_devices")
        gl = QtWidgets.QGridLayout(g)
        self.cmb_in = QtWidgets.QComboBox()
        self.cmb_out = QtWidgets.QComboBox()
        for cmb in (self.cmb_in, self.cmb_out):
            cmb.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLength)
            cmb.setMinimumContentsLength(24)
            cmb.currentIndexChanged.connect(self._on_device_changed)
        self._tip(self.cmb_in, "tip_mic")
        self._tip(self.cmb_out, "tip_speaker")
        gl.addWidget(self._label("lbl_mic", "tip_mic"), 0, 0)
        gl.addWidget(self.cmb_in, 0, 1)
        gl.addWidget(self._label("lbl_speaker", "tip_speaker"), 1, 0)
        gl.addWidget(self.cmb_out, 1, 1)
        row = QtWidgets.QHBoxLayout()
        self.btn_refresh = self._button("btn_refresh", "tip_refresh", lambda: self.refresh_devices(True))
        self.chk_allapi = QtWidgets.QCheckBox()
        self._reg(self.chk_allapi.setText, "chk_allapi")
        self._tip(self.chk_allapi, "tip_allapi")
        self.chk_allapi.toggled.connect(lambda _c: self.refresh_devices())
        row.addWidget(self.btn_refresh)
        row.addWidget(self.chk_allapi)
        row.addStretch(1)
        gl.addLayout(row, 2, 0, 1, 2)
        gl.addWidget(self._label("lbl_level", "tip_level"), 3, 0, 1, 2)
        self.meter = LevelMeter()
        self._tip(self.meter, "tip_level")
        gl.addWidget(self.meter, 4, 0, 1, 2)
        self.btn_test = self._button("btn_test_mic", "tip_test_mic")
        self.btn_test.setCheckable(True)
        self.btn_test.toggled.connect(self.toggle_monitor)
        gl.addWidget(self.btn_test, 5, 0, 1, 2)
        self.lbl_audio_err = QtWidgets.QLabel()
        self.lbl_audio_err.setObjectName("warn")
        self.lbl_audio_err.setWordWrap(True)
        self.lbl_audio_err.hide()
        gl.addWidget(self.lbl_audio_err, 6, 0, 1, 2)
        gl.setColumnStretch(1, 1)
        v.addWidget(g)

        # сигнал
        g = self._group("grp_signal")
        sl = QtWidgets.QGridLayout(g)
        self.cmb_type = QtWidgets.QComboBox()
        for i, (code, key) in enumerate(TYPES):
            self.cmb_type.addItem("", code)
            self._reg(lambda t, i=i: self.cmb_type.setItemText(i, t), key)
        self._tip(self.cmb_type, "tip_type")
        self.sp_freq = self._dspin(1, 96000, 1500, 1, 100, "u_hz", "tip_freq")
        self.sp_fstart = self._dspin(1, 96000, 100, 1, 100, "u_hz", "tip_fstart")
        self.sp_fend = self._dspin(1, 96000, 2500, 1, 100, "u_hz", "tip_fend")
        self.sp_fstep = self._dspin(0.1, 96000, 100, 1, 10, "u_hz", "tip_fstep")
        self.sp_sweep_pause = self._dspin(0, 600, 1, 1, 0.5, "u_s", "tip_sweep_pause")
        self.sp_duration = self._dspin(0.1, 600, 10, 1, 1, "u_s", "tip_duration")
        self.sp_cycles = self._ispin(1, 1000, 1, 1, None, "tip_cycles")
        self.sp_cycle_pause = self._dspin(0, 600, 2, 1, 0.5, "u_s", "tip_cycle_pause")
        self.sp_amp = self._ispin(1, 100, 100, 5, "u_pct", "tip_amp")
        self.sp_fs = self._ispin(8000, 192000, 44100, 1000, "u_hz", "tip_fs")
        rows = [("sig_type", "lbl_type", self.cmb_type, "tip_type"),
                ("freq", "lbl_freq", self.sp_freq, "tip_freq"),
                ("fstart", "lbl_fstart", self.sp_fstart, "tip_fstart"),
                ("fend", "lbl_fend", self.sp_fend, "tip_fend"),
                ("fstep", "lbl_fstep", self.sp_fstep, "tip_fstep"),
                ("sweep_pause", "lbl_sweep_pause", self.sp_sweep_pause, "tip_sweep_pause"),
                ("duration", "lbl_duration", self.sp_duration, "tip_duration"),
                ("cycles", "lbl_cycles", self.sp_cycles, "tip_cycles"),
                ("cycle_pause", "lbl_cycle_pause", self.sp_cycle_pause, "tip_cycle_pause"),
                ("amp", "lbl_amp", self.sp_amp, "tip_amp"),
                ("fs", "lbl_fs", self.sp_fs, "tip_fs")]
        self._sig_rows = {}
        for r, (name, lkey, widget, tip) in enumerate(rows):
            lab = self._label(lkey, tip)
            sl.addWidget(lab, r, 0)
            sl.addWidget(widget, r, 1)
            self._sig_rows[name] = (lab, widget)
        sl.setColumnStretch(1, 1)
        v.addWidget(g)

        # сохранение
        g = self._group("grp_save")
        vl = QtWidgets.QVBoxLayout(g)
        self.ed_dir = QtWidgets.QLineEdit()
        self.ed_dir.setReadOnly(True)
        self._tip(self.ed_dir, "tip_dir")
        vl.addWidget(self.ed_dir)
        r = QtWidgets.QHBoxLayout()
        r.addWidget(self._button("btn_browse_dir", "tip_browse_dir", self.choose_dir))
        r.addWidget(self._button("btn_open_dir", "tip_open_dir",
                                 lambda: utils.open_folder(self.results_dir)))
        vl.addLayout(r)
        v.addWidget(g)

        bv = QtWidgets.QVBoxLayout()
        bv.setSpacing(6)
        self.lbl_estimate = QtWidgets.QLabel()
        self.lbl_estimate.setObjectName("estimate")
        self.lbl_estimate.setWordWrap(True)
        bv.addWidget(self.lbl_estimate)
        self.lbl_warn = QtWidgets.QLabel()
        self.lbl_warn.setObjectName("warn")
        self.lbl_warn.setWordWrap(True)
        bv.addWidget(self.lbl_warn)

        r = QtWidgets.QHBoxLayout()
        self.btn_start = self._button("btn_start", "tip_start", self.start_measurement, "primary")
        self.btn_stop = self._button("btn_stop", "tip_stop", self.stop_measurement, "danger")
        self.btn_stop.setEnabled(False)
        r.addWidget(self.btn_start, 2)
        r.addWidget(self.btn_stop, 1)
        bv.addLayout(r)
        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setFormat("%p%")
        bv.addWidget(self.progress)
        self.lbl_status = QtWidgets.QLabel()
        self.lbl_status.setWordWrap(True)
        bv.addWidget(self.lbl_status)
        v.addStretch(1)

        for w in (self.sp_freq, self.sp_fstart, self.sp_fend, self.sp_fstep, self.sp_sweep_pause,
                  self.sp_duration, self.sp_cycles, self.sp_cycle_pause, self.sp_amp, self.sp_fs):
            w.valueChanged.connect(lambda _v: self.validate())
        self.cmb_type.currentIndexChanged.connect(self._on_type_changed)

        page = QtWidgets.QWidget()
        h = QtWidgets.QHBoxLayout(page)
        h.setContentsMargins(8, 4, 8, 4)
        scroll = self._scroll(panel)
        left = QtWidgets.QWidget()
        left.setFixedWidth(scroll.width())
        ll = QtWidgets.QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(6)
        ll.addWidget(scroll, 1)
        ll.addLayout(bv)
        h.addWidget(left)
        self.plot_live = PlotWidget(name_prefix="spectrum")
        self.plot_live.message.connect(self.statusBar().showMessage)
        h.addWidget(self.plot_live, 1)
        return page

    # ---- вкладка «Анализ»
    def _build_analysis_tab(self):
        panel = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(panel)
        v.setContentsMargins(4, 8, 4, 8)
        v.setSpacing(6)

        g = self._group("grp_meas")
        vl = QtWidgets.QVBoxLayout(g)
        self.lst = QtWidgets.QListWidget()
        self.lst.setMinimumHeight(100)
        self.lst.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self._tip(self.lst, "tip_list")
        self.lst.itemChanged.connect(self._on_item_changed)
        vl.addWidget(self.lst)
        self.lbl_drop = self._label("hint_drop", name="hint")
        self.lbl_drop.setWordWrap(True)
        vl.addWidget(self.lbl_drop)
        r = QtWidgets.QHBoxLayout()
        r.addWidget(self._button("btn_add_files", "tip_add_files", self.add_files))
        r.addWidget(self._button("btn_remove", "tip_remove", self.remove_selected))
        r.addWidget(self._button("btn_clear", "tip_clear", self.clear_all))
        vl.addLayout(r)
        v.addWidget(g)

        g = self._group("grp_ref")
        vl = QtWidgets.QVBoxLayout(g)
        self.lbl_ref = QtWidgets.QLabel()
        self.lbl_ref.setWordWrap(True)
        vl.addWidget(self.lbl_ref)
        r = QtWidgets.QHBoxLayout()
        r.addWidget(self._button("btn_ref_load", "tip_ref_load", self.load_reference))
        r.addWidget(self._button("btn_ref_sel", "tip_ref_sel", self.reference_from_selected))
        r.addWidget(self._button("btn_ref_clear", "tip_ref_clear", self.clear_reference))
        vl.addLayout(r)
        v.addWidget(g)

        g = self._group("grp_view")
        gl = QtWidgets.QGridLayout(g)
        self.cmb_mode = QtWidgets.QComboBox()
        for i, (code, key) in enumerate(MODES):
            self.cmb_mode.addItem("", code)
            self._reg(lambda t, i=i: self.cmb_mode.setItemText(i, t), key)
        self._tip(self.cmb_mode, "tip_mode")
        self.cmb_xunit = QtWidgets.QComboBox()
        for i, (code, key) in enumerate([("hz", "u_hz"), ("khz", "u_khz")]):
            self.cmb_xunit.addItem("", code)
            self._reg(lambda t, i=i: self.cmb_xunit.setItemText(i, t), key)
        self._tip(self.cmb_xunit, "tip_xunit")
        self.chk_xlog = QtWidgets.QCheckBox()
        self._reg(self.chk_xlog.setText, "chk_xlog")
        self._tip(self.chk_xlog, "tip_xlog")
        self.chk_ydb = QtWidgets.QCheckBox()
        self._reg(self.chk_ydb.setText, "chk_ydb")
        self._tip(self.chk_ydb, "tip_ydb")
        self.chk_range_auto = QtWidgets.QCheckBox()
        self._reg(self.chk_range_auto.setText, "chk_range_auto")
        self._tip(self.chk_range_auto, "tip_range_auto")
        self.chk_range_auto.setChecked(True)
        self.sp_xmin = self._dspin(0, 96000, 0, 1, 100, "u_hz", "tip_xmin")
        self.sp_xmax = self._dspin(1, 96000, 5000, 1, 100, "u_hz", "tip_xmax")
        gl.addWidget(self._label("lbl_mode", "tip_mode"), 0, 0)
        gl.addWidget(self.cmb_mode, 0, 1)
        gl.addWidget(self._label("lbl_xunit", "tip_xunit"), 1, 0)
        gl.addWidget(self.cmb_xunit, 1, 1)
        gl.addWidget(self.chk_xlog, 2, 0, 1, 2)
        gl.addWidget(self.chk_ydb, 3, 0, 1, 2)
        gl.addWidget(self.chk_range_auto, 4, 0, 1, 2)
        gl.addWidget(self._label("lbl_xmin", "tip_xmin"), 5, 0)
        gl.addWidget(self.sp_xmin, 5, 1)
        gl.addWidget(self._label("lbl_xmax", "tip_xmax"), 6, 0)
        gl.addWidget(self.sp_xmax, 6, 1)
        gl.setColumnStretch(1, 1)
        v.addWidget(g)

        g = self._group("grp_filter")
        gl = QtWidgets.QGridLayout(g)
        self.chk_filter = QtWidgets.QCheckBox()
        self._reg(self.chk_filter.setText, "chk_filter")
        self._tip(self.chk_filter, "tip_filter")
        self.sp_flow = self._dspin(1, 96000, 200, 1, 50, "u_hz", "tip_flow")
        self.sp_fhigh = self._dspin(1, 96000, 2700, 1, 50, "u_hz", "tip_fhigh")
        self.sp_forder = self._ispin(1, 20, 4, 1, None, "tip_forder")
        gl.addWidget(self.chk_filter, 0, 0, 1, 2)
        gl.addWidget(self._label("lbl_flow", "tip_flow"), 1, 0)
        gl.addWidget(self.sp_flow, 1, 1)
        gl.addWidget(self._label("lbl_fhigh", "tip_fhigh"), 2, 0)
        gl.addWidget(self.sp_fhigh, 2, 1)
        gl.addWidget(self._label("lbl_forder", "tip_forder"), 3, 0)
        gl.addWidget(self.sp_forder, 3, 1)
        gl.setColumnStretch(1, 1)
        v.addWidget(g)

        self.lbl_an_status = QtWidgets.QLabel()
        self.lbl_an_status.setObjectName("warn")
        self.lbl_an_status.setWordWrap(True)
        v.addWidget(self.lbl_an_status)
        v.addStretch(1)

        for sig in (self.cmb_mode.currentIndexChanged, self.cmb_xunit.currentIndexChanged,
                    self.chk_xlog.toggled, self.chk_ydb.toggled, self.chk_range_auto.toggled,
                    self.chk_filter.toggled, self.sp_xmin.valueChanged, self.sp_xmax.valueChanged,
                    self.sp_flow.valueChanged, self.sp_fhigh.valueChanged,
                    self.sp_forder.valueChanged):
            sig.connect(lambda *_a: self.schedule_render())
        self.chk_range_auto.toggled.connect(self._sync_range_enabled)
        self.chk_filter.toggled.connect(self._sync_filter_enabled)
        self.cmb_mode.currentIndexChanged.connect(self._sync_mode)

        page = QtWidgets.QWidget()
        h = QtWidgets.QHBoxLayout(page)
        h.setContentsMargins(8, 4, 8, 4)
        h.addWidget(self._scroll(panel))
        self.plot = PlotWidget(name_prefix="analysis")
        self.plot.message.connect(self.statusBar().showMessage)
        h.addWidget(self.plot, 1)
        return page

    # ------------------------------------------------------------- translation
    def retranslate(self):
        for fn, key in self._tr_items:
            fn(tr(key))
        self.m_file.setTitle(tr("menu_file"))
        self.a_open.setText(tr("menu_open_files"))
        self.a_folder.setText(tr("menu_open_folder"))
        self.a_quit.setText(tr("menu_quit"))
        self.m_lang.setTitle(tr("menu_language"))
        self.m_help.setTitle(tr("menu_help"))
        self.a_guide.setText(tr("menu_guide"))
        self.a_about.setText(tr("menu_about"))
        self.tabs.setTabText(0, tr("tab_measure"))
        self.tabs.setTabText(1, tr("tab_analysis"))
        self.setWindowTitle(tr("app_title"))
        self.ed_dir.setText(self.results_dir)
        self.plot.retranslate()
        self.plot_live.retranslate()
        self.meter.update()
        self._set_ref_label()
        self._refresh_status()
        self.validate()
        self._redraw_preview()
        self.schedule_render()

    def change_language(self, code):
        set_language(code)
        self.store.set("lang", code)
        self.retranslate()

    # ---------------------------------------------------------------- devices
    def refresh_devices(self, reinit=False):
        if audio.sd is None:
            self.lbl_audio_err.setText(tr("err_no_audio_lib", detail=audio.SD_ERROR))
            self.lbl_audio_err.show()
            return
        self.lbl_audio_err.hide()
        saved_in = self.cmb_in.currentData(Qt.UserRole + 1) or str(self.store.get("in_dev", ""))
        saved_out = self.cmb_out.currentData(Qt.UserRole + 1) or str(self.store.get("out_dev", ""))
        try:
            if reinit:
                self.stop_monitor()
                audio.reinitialize()
            inputs, outputs, def_in, def_out = audio.list_devices(self.chk_allapi.isChecked())
        except Exception as exc:
            self.lbl_audio_err.setText(tr("err_audio", detail=str(exc)))
            self.lbl_audio_err.show()
            return
        for cmb, devs, saved, default in ((self.cmb_in, inputs, saved_in, def_in),
                                          (self.cmb_out, outputs, saved_out, def_out)):
            cmb.blockSignals(True)
            cmb.clear()
            pick = 0
            for i, d in enumerate(devs):
                cmb.addItem(d.label, d.index)
                cmb.setItemData(i, d.name, Qt.UserRole + 1)
                cmb.setItemData(i, d.label, Qt.ToolTipRole)
                if saved and d.name == saved:
                    pick = i
                elif not saved and d.index == default:
                    pick = i
            if devs:
                cmb.setCurrentIndex(pick)
            cmb.blockSignals(False)
        self.validate()

    def _on_device_changed(self, _i):
        if self.btn_test.isChecked():
            self.toggle_monitor(True)
        self.validate()

    def toggle_monitor(self, on):
        self.stop_monitor()
        if not on:
            return
        dev = self.cmb_in.currentData()
        if dev is None:
            self.btn_test.setChecked(False)
            return
        try:
            self.monitor = audio.LevelMonitor(dev, audio.default_samplerate(dev))
        except Exception as exc:
            self.btn_test.blockSignals(True)
            self.btn_test.setChecked(False)
            self.btn_test.blockSignals(False)
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr("err_audio", detail=str(exc)))
            return
        self.meter.set_active(True)
        self._mon_timer.start()

    def stop_monitor(self):
        if getattr(self, "_mon_timer", None):
            self._mon_timer.stop()
        if self.monitor:
            self.monitor.stop()
            self.monitor = None
        if not (self.worker and self.worker.isRunning()):
            self.meter.set_active(False)

    def _poll_monitor(self):
        if self.monitor:
            self.meter.push(self.monitor.pop_peak())

    # ------------------------------------------------------------- parameters
    def _on_type_changed(self, _i):
        typ = self.cmb_type.currentData()
        visible = {
            "sin": {"freq", "duration", "cycles", "cycle_pause", "amp", "fs"},
            "chirp": {"fstart", "fend", "duration", "cycles", "cycle_pause", "amp", "fs"},
            "sweep": {"fstart", "fend", "fstep", "sweep_pause", "duration", "cycles",
                      "cycle_pause", "amp", "fs"},
        }[typ]
        for name, (lab, widget) in self._sig_rows.items():
            show = name == "sig_type" or name in visible
            lab.setVisible(show)
            widget.setVisible(show)
        self.validate()

    def collect_params(self):
        typ = self.cmb_type.currentData()
        p = {"type": typ, "duration": self.sp_duration.value(),
             "sample_rate": self.sp_fs.value(), "cycles": self.sp_cycles.value(),
             "cycles_pause": self.sp_cycle_pause.value(),
             "amplitude": self.sp_amp.value() / 100.0}
        if typ == "sin":
            p["freq"] = self.sp_freq.value()
        else:
            p["f_start"] = self.sp_fstart.value()
            p["f_end"] = self.sp_fend.value()
        if typ == "sweep":
            p["f_step"] = self.sp_fstep.value()
            p["sweep pause"] = self.sp_sweep_pause.value()
        return p

    def validate(self):
        if not hasattr(self, "btn_start"):
            return []
        p = self.collect_params()
        errs = []
        if audio.sd is None:
            errs.append(tr("val_no_audio"))
        elif not self.cmb_in.count() or not self.cmb_out.count():
            errs.append(tr("val_no_devices"))
        nyq = p["sample_rate"] / 2
        if p["type"] == "sin":
            fmax = p["freq"]
        else:
            fmax = p["f_end"]
            if p["f_start"] >= p["f_end"]:
                errs.append(tr("val_f_range"))
        if fmax >= nyq:
            errs.append(tr("val_nyquist", fmax=f"{fmax:g}", nyq=f"{nyq:g}"))
        n_freq = 1
        if p["type"] == "sweep" and p["f_end"] > p["f_start"]:
            n_freq = int((p["f_end"] - p["f_start"]) / p["f_step"] + 1e-9) + 1
            if n_freq > 5000:
                errs.append(tr("val_too_many", n=n_freq))
        per = p["cycles"] * p["duration"] + (p["cycles"] - 1) * p["cycles_pause"]
        total = n_freq * per + ((n_freq - 1) * p["sweep pause"] if p["type"] == "sweep" else 0)
        lang = current_language()
        if p["type"] == "sweep":
            self.lbl_estimate.setText(tr("estimate_sweep", time=utils.format_duration(total, lang),
                                         n=n_freq, cycles=p["cycles"]))
        else:
            self.lbl_estimate.setText(tr("estimate_single", time=utils.format_duration(total, lang),
                                         cycles=p["cycles"]))
        self.lbl_warn.setText("\n".join("• " + e for e in errs))
        self.lbl_warn.setVisible(bool(errs))
        running = bool(self.worker and self.worker.isRunning())
        self.btn_start.setEnabled(not errs and not running)
        return errs

    def choose_dir(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(self, tr("dlg_choose_dir"), self.results_dir)
        if path:
            self.results_dir = path
            self.ed_dir.setText(path)
            self.plot_live.start_dir = self.plot.start_dir = path

    # --------------------------------------------------------------- measuring
    def _set_running(self, running):
        for w in (self.cmb_in, self.cmb_out, self.btn_refresh, self.chk_allapi, self.btn_test,
                  self.cmb_type, self.sp_freq, self.sp_fstart, self.sp_fend, self.sp_fstep,
                  self.sp_sweep_pause, self.sp_duration, self.sp_cycles, self.sp_cycle_pause,
                  self.sp_amp, self.sp_fs):
            w.setEnabled(not running)
        self.btn_stop.setEnabled(running)
        self.validate()

    def start_measurement(self):
        if self.validate():
            return
        p = self.collect_params()
        in_dev, out_dev = self.cmb_in.currentData(), self.cmb_out.currentData()
        try:
            Path(self.results_dir).mkdir(parents=True, exist_ok=True)
            probe = Path(self.results_dir) / ".write_test"
            probe.write_text("ok")
            probe.unlink()
        except OSError as exc:
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr("err_dir", detail=str(exc)))
            return
        self.stop_monitor()
        self.btn_test.blockSignals(True)
        self.btn_test.setChecked(False)
        self.btn_test.blockSignals(False)
        try:
            audio.check_devices(in_dev, out_dev, p["sample_rate"])
        except ToolkitError as exc:
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr(exc.key, **exc.params))
            return
        self._save_settings()
        self._last_preview = None
        self.plot_live.show_placeholder(tr("preview_wait"))
        self.progress.setValue(0)
        self.worker = audio.MeasurementWorker(
            p, in_dev, out_dev, self.results_dir,
            (self.cmb_in.currentText(), self.cmb_out.currentText()), self)
        self.worker.progress.connect(self._on_progress)
        self.worker.level.connect(self.meter.push)
        self.worker.preview.connect(self._on_preview)
        self.worker.done.connect(self._on_done)
        self.worker.failed.connect(self._on_failed)
        self.worker.cancelled.connect(self._on_cancelled)
        self.worker.finished.connect(self._on_thread_finished)
        self.meter.set_active(True)
        self._set_running(True)
        self._set_status("starting")
        self.worker.start()

    def stop_measurement(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.btn_stop.setEnabled(False)
            self._set_status("stopping")

    def _on_progress(self, frac, info):
        self.progress.setValue(int(frac * 1000))
        if info.get("finished"):
            return
        left = utils.format_duration(info.get("remaining", 0), current_language())
        if info.get("freq") is not None:
            self._set_status("sweep", freq=f"{info['freq']:g}", idx=info["idx"], n=info["n"],
                             cycle=info["cycle"], cycles=info["cycles"], left=left)
        else:
            self._set_status("single", cycle=info["cycle"], cycles=info["cycles"], left=left)

    def _on_preview(self, freq, amp, is_points):
        self._last_preview = (np.asarray(freq), np.asarray(amp), bool(is_points))
        self._redraw_preview()

    def _redraw_preview(self):
        if not hasattr(self, "plot_live"):
            return
        if not self._last_preview:
            self.plot_live.show_placeholder(tr("preview_wait"))
            return
        freq, amp, is_points = self._last_preview
        p = self.collect_params() if not (self.worker and self.worker.isRunning()) else self.worker.params
        if p["type"] == "sin":
            lo, hi = max(0.0, p["freq"] * 0.5), p["freq"] * 1.5
        else:
            lo, hi = max(0.0, p["f_start"] * 0.8), p["f_end"] * 1.1
        curve = {"x": freq, "y": amp, "label": None, "color": PALETTE[0],
                 "marker": "o" if is_points else None}
        self.plot_live.render(
            [{"ylabel": tr("y_amp"), "curves": [curve]}], tr("x_freq", unit=tr("u_hz")),
            xlim=(lo, hi), title=tr("preview_title_sweep" if is_points else "preview_title"))

    def _on_done(self, res):
        self.progress.setValue(1000)
        # финальный график и PNG рядом с данными
        self._last_preview = (res.freq, res.amp, res.is_sweep)
        self._redraw_preview()
        try:
            self.plot_live.figure.savefig(Path(res.path) / "spectrum.png", dpi=200)
        except Exception:
            pass
        label = dict((c, tr(k)) for c, k in TYPES)[res.params["type"]]
        name = f"{label} {res.started.strftime('%d.%m %H:%M:%S')}"
        m = Measurement(name=name, path=results.main_data_file(res.path, res.is_sweep),
                        kind="spectrum", freq=np.asarray(res.freq), amp=np.asarray(res.amp))
        self._add_measurement(m)
        self._set_status("done", path=res.path, partial=res.partial, clipped=res.clipped,
                         n=res.n_points)
        self.statusBar().showMessage(tr("added_to_analysis"), 8000)

    def _on_failed(self, key, params):
        self._set_status("idle")
        QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr(key, **params))

    def _on_cancelled(self):
        self._set_status("cancelled")

    def _on_thread_finished(self):
        self.meter.set_active(False)
        self._set_running(False)
        if self.worker:
            self.worker.deleteLater()
            self.worker = None
        self.validate()

    def _set_status(self, state, **kw):
        self._status_state = (state, kw)
        self._refresh_status()

    def _refresh_status(self):
        state, kw = self._status_state
        warn = False
        if state == "idle":
            text = tr("status_idle")
        elif state == "starting":
            text = tr("status_starting")
        elif state == "stopping":
            text = tr("status_stopping")
        elif state == "cancelled":
            text = tr("status_cancelled")
        elif state == "sweep":
            text = tr("status_sweep", **kw)
        elif state == "single":
            text = tr("status_single", **kw)
        else:  # done
            text = tr("status_done_partial" if kw["partial"] else "status_done", **kw)
            if kw["clipped"]:
                text += "\n" + tr("status_clipped")
                warn = True
        self.lbl_status.setObjectName("warn" if warn else "")
        self.lbl_status.setStyleSheet("color:#b45309;font-weight:600;" if warn else "")
        self.lbl_status.setText(text)

    # ---------------------------------------------------------------- analysis
    def _make_icon(self, color):
        pm = QtGui.QPixmap(14, 14)
        pm.fill(Qt.transparent)
        p = QtGui.QPainter(pm)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setBrush(QtGui.QColor(color))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 2, 14, 10, 3, 3)
        p.end()
        return QtGui.QIcon(pm)

    def _add_measurement(self, m: Measurement):
        m.color = PALETTE[self._color_i % len(PALETTE)]
        self._color_i += 1
        item = QtWidgets.QListWidgetItem(m.name)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEditable)
        item.setCheckState(Qt.Checked)
        item.setIcon(self._make_icon(m.color))
        item.setData(Qt.UserRole, m)
        item.setToolTip(m.path)
        self.lst.blockSignals(True)
        self.lst.addItem(item)
        self.lst.blockSignals(False)
        self.schedule_render()

    def _measurements(self, only_checked=True):
        out = []
        for i in range(self.lst.count()):
            it = self.lst.item(i)
            if not only_checked or it.checkState() == Qt.Checked:
                out.append(it.data(Qt.UserRole))
        return out

    def _on_item_changed(self, item):
        item.data(Qt.UserRole).name = item.text()
        self.schedule_render()

    def _start_dir(self):
        return str(self.store.get("last_open_dir", self.results_dir))

    def add_files(self):
        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self, tr("dlg_open_files"), self._start_dir(), tr("filter_files"))
        if paths:
            self.store.set("last_open_dir", os.path.dirname(paths[0]))
            self.tabs.setCurrentIndex(1)
            self.load_paths(paths)

    def load_paths(self, paths):
        errors = []
        for path in paths:
            try:
                self._add_measurement(dsp.load_measurement(path))
            except ToolkitError as exc:
                errors.append(tr(exc.key, **exc.params))
        if errors:
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), "\n\n".join(errors))

    def remove_selected(self):
        for item in self.lst.selectedItems():
            self.lst.takeItem(self.lst.row(item))
        self.schedule_render()

    def clear_all(self):
        self.lst.clear()
        self.schedule_render()

    def load_reference(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("dlg_open_ref"), self._start_dir(), tr("filter_files"))
        if not path:
            return
        self.store.set("last_open_dir", os.path.dirname(path))
        try:
            self.reference = dsp.load_measurement(path)
            self.reference.color = REFERENCE_COLOR
        except ToolkitError as exc:
            QtWidgets.QMessageBox.warning(self, tr("dlg_error"), tr(exc.key, **exc.params))
            return
        self._set_ref_label()
        self.schedule_render()

    def reference_from_selected(self):
        items = self.lst.selectedItems()
        if not items:
            QtWidgets.QMessageBox.information(self, tr("dlg_info"), tr("msg_select_first"))
            return
        self.reference = items[0].data(Qt.UserRole)
        self._set_ref_label()
        self.schedule_render()

    def clear_reference(self):
        self.reference = None
        self._set_ref_label()
        self.schedule_render()

    def _set_ref_label(self):
        if not hasattr(self, "lbl_ref"):
            return
        self.lbl_ref.setText(self.reference.name if self.reference else tr("ref_none"))
        self.lbl_ref.setObjectName("" if self.reference else "hint")
        self.lbl_ref.setStyleSheet("" if self.reference else "color:#64748b;")

    def _sync_range_enabled(self):
        manual = not self.chk_range_auto.isChecked()
        self.sp_xmin.setEnabled(manual)
        self.sp_xmax.setEnabled(manual)

    def _sync_filter_enabled(self):
        on = self.chk_filter.isChecked()
        for w in (self.sp_flow, self.sp_fhigh, self.sp_forder):
            w.setEnabled(on)

    def _sync_mode(self):
        self.chk_ydb.setEnabled(self.cmb_mode.currentData() != "tl")

    def schedule_render(self):
        if hasattr(self, "_render_timer"):
            self._render_timer.start()

    def _filter_params(self):
        if not self.chk_filter.isChecked():
            return None
        return {"f_low": self.sp_flow.value(), "f_high": self.sp_fhigh.value(),
                "order": self.sp_forder.value()}

    def render_analysis(self):
        self.lbl_an_status.setText("")
        meas = [m for m in self._measurements() if m is not self.reference]
        mode = self.cmb_mode.currentData()
        ref = self.reference
        if not meas and not (ref and mode == "spectrum"):
            self.plot.show_placeholder(tr("plot_empty"))
            return
        if mode in ("tl", "both") and ref is None:
            self.plot.show_placeholder(tr("plot_need_ref"))
            return
        try:
            fp = self._filter_params()
            specs = [(m, *m.spectrum(fp)) for m in meas]
            ref_spec = ref.spectrum(fp) if ref is not None else None
            panels = []
            ranges = []
            for m, f, a in specs:
                ranges.append(dsp.significant_range(f, a))
            if ref_spec is not None:
                ranges.append(dsp.significant_range(*ref_spec))

            if mode in ("spectrum", "both"):
                curves = []
                if self.chk_ydb.isChecked():
                    peaks = [np.nanmax(a) for _m, _f, a in specs]
                    if ref_spec is not None:
                        peaks.append(np.nanmax(ref_spec[1]))
                    norm = max(peaks) if peaks else 1.0
                    ylabel = tr("y_db")
                else:
                    norm = None
                    ylabel = tr("y_amp")
                for m, f, a in specs:
                    curves.append({"x": f, "y": dsp.to_db(a, norm) if norm else a, "label": m.name,
                                   "color": m.color, "marker": "o" if len(f) < 300 else None})
                if ref_spec is not None:
                    f, a = ref_spec
                    curves.append({"x": f, "y": dsp.to_db(a, norm) if norm else a,
                                   "label": tr("ref_prefix") + ref.name, "color": REFERENCE_COLOR,
                                   "style": "--", "marker": "o" if len(f) < 300 else None})
                panels.append({"title": tr("title_spectrum") if mode == "both" else "",
                               "ylabel": ylabel, "curves": curves})

            if mode in ("tl", "both"):
                curves, interpolated = [], False
                for m, f, a in specs:
                    tl, interp = dsp.transmission_loss(f, a, *ref_spec)
                    interpolated |= interp
                    curves.append({"x": f, "y": tl, "label": m.name, "color": m.color,
                                   "marker": "o" if len(f) < 300 else None})
                panels.append({"title": tr("title_tl") if mode == "both" else "",
                               "ylabel": tr("y_tl"), "hline": 0.0, "curves": curves})
                if interpolated:
                    self.lbl_an_status.setText(tr("note_interp"))
                    self.lbl_an_status.setStyleSheet("color:#475569;")
                else:
                    self.lbl_an_status.setStyleSheet("")

            # диапазон по X
            if not self.chk_range_auto.isChecked():
                lo, hi = self.sp_xmin.value(), self.sp_xmax.value()
                xlim = (lo, hi) if hi > lo else None
            elif fp:
                xlim = (fp["f_low"], fp["f_high"])
            else:
                lo = min(r[0] for r in ranges)
                hi = max(r[1] for r in ranges)
                pad = 0.08 * (hi - lo)
                xlim = (max(0.0, lo - pad), hi + pad) if hi > lo else None
            khz = self.cmb_xunit.currentData() == "khz"
            xlabel = tr("x_freq", unit=tr("u_khz" if khz else "u_hz"))
            self.plot.render(panels, xlabel, xlim=xlim,
                             xscale="log" if self.chk_xlog.isChecked() else "linear",
                             x_div=1000.0 if khz else 1.0)
        except ToolkitError as exc:
            self.plot.show_placeholder(tr(exc.key, **exc.params))
            self.lbl_an_status.setStyleSheet("")
            self.lbl_an_status.setText(tr(exc.key, **exc.params))

    # --------------------------------------------------------------- drag&drop
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        paths = [p for p in paths if p.lower().endswith((".wav", ".txt", ".csv", ".dat"))]
        if paths:
            self.tabs.setCurrentIndex(1)
            self.load_paths(paths)

    # ------------------------------------------------------------------ dialogs
    def show_guide(self):
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle(tr("menu_guide"))
        box.setTextFormat(Qt.RichText)
        box.setText(tr("guide_text"))
        box.exec_()

    def show_about(self):
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle(tr("menu_about"))
        box.setTextFormat(Qt.RichText)
        box.setText(tr("about_text", version=__version__, url=REPO_URL))
        box.exec_()

    # ----------------------------------------------------------------- settings
    def _persisted(self):
        return {
            "type": self.cmb_type, "freq": self.sp_freq, "fstart": self.sp_fstart,
            "fend": self.sp_fend, "fstep": self.sp_fstep, "sweep_pause": self.sp_sweep_pause,
            "duration": self.sp_duration, "cycles": self.sp_cycles,
            "cycle_pause": self.sp_cycle_pause, "amp": self.sp_amp, "fs": self.sp_fs,
            "all_api": self.chk_allapi,
            "mode": self.cmb_mode, "xunit": self.cmb_xunit, "xlog": self.chk_xlog,
            "ydb": self.chk_ydb, "range_auto": self.chk_range_auto, "xmin": self.sp_xmin,
            "xmax": self.sp_xmax, "flt_on": self.chk_filter, "flt_low": self.sp_flow,
            "flt_high": self.sp_fhigh, "flt_order": self.sp_forder,
        }

    def _save_settings(self):
        s = self.store
        for key, w in self._persisted().items():
            if isinstance(w, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
                s.set(key, w.value())
            elif isinstance(w, QtWidgets.QCheckBox):
                s.set(key, w.isChecked())
            elif isinstance(w, QtWidgets.QComboBox):
                s.set(key, w.currentData())
        s.set("results_dir", self.results_dir)
        s.set("lang", current_language())
        if self.cmb_in.count():
            s.set("in_dev", self.cmb_in.currentData(Qt.UserRole + 1))
        if self.cmb_out.count():
            s.set("out_dev", self.cmb_out.currentData(Qt.UserRole + 1))
        s.set("geometry", self.saveGeometry())
        s.sync()

    def _load_settings(self):
        s = self.store
        for key, w in self._persisted().items():
            raw = s.get(key)
            if raw is None:
                continue
            try:
                if isinstance(w, QtWidgets.QDoubleSpinBox):
                    w.setValue(float(raw))
                elif isinstance(w, QtWidgets.QSpinBox):
                    w.setValue(int(float(raw)))
                elif isinstance(w, QtWidgets.QCheckBox):
                    w.setChecked(str(raw).lower() == "true")
                elif isinstance(w, QtWidgets.QComboBox):
                    idx = w.findData(str(raw))
                    if idx >= 0:
                        w.setCurrentIndex(idx)
            except (TypeError, ValueError):
                pass
        geo = s.get("geometry")
        if geo is not None:
            self.restoreGeometry(geo)
        self.plot_live.start_dir = self.plot.start_dir = self.results_dir
        self._on_type_changed(0)
        self._sync_range_enabled()
        self._sync_filter_enabled()
        self._sync_mode()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            answer = QtWidgets.QMessageBox.question(
                self, tr("dlg_quit_title"), tr("dlg_quit_running"),
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No)
            if answer != QtWidgets.QMessageBox.Yes:
                event.ignore()
                return
            self.worker.cancel()
            self.worker.wait(5000)
        self.stop_monitor()
        self._save_settings()
        event.accept()
