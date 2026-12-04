import numpy as np
import pytest

pytest.importorskip("PyQt5")
from PyQt5 import QtWidgets

import fake_sounddevice as fake
from sound_toolkit import audio, theme
from sound_toolkit.dsp import Measurement
from sound_toolkit.i18n import tr


@pytest.fixture(scope="module")
def app():
    a = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    a.setStyle("Fusion")
    a.setStyleSheet(theme.STYLESHEET)
    return a


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    monkeypatch.setattr(audio, "sd", fake)
    from sound_toolkit.mainwindow import MainWindow
    from sound_toolkit.settings import Store
    store = Store()
    store._q.clear()
    store.set("results_dir", str(tmp_path))
    store.set("lang", "ru")
    w = MainWindow(store)
    w.show()
    yield w
    w.worker = None
    w.close()


def test_validation_blocks_start(window):
    assert window.btn_start.isEnabled()
    window.cmb_type.setCurrentIndex(window.cmb_type.findData("chirp"))
    window.sp_fstart.setValue(2000)
    window.sp_fend.setValue(1000)
    assert not window.btn_start.isEnabled() and "меньше" in window.lbl_warn.text()
    window.sp_fend.setValue(30000)       # выше частоты Найквиста для 44100 Гц
    assert not window.btn_start.isEnabled()


def test_analysis_modes_and_language_switch(window):
    f = np.arange(0, 20000.0, 5.0)
    for name, f0 in (("A", 800), ("B", 1200)):
        window._add_measurement(Measurement(name=name, freq=f, amp=np.exp(-((f - f0) / 300) ** 2) + 0.01))
    window.reference = Measurement(name="ref", freq=f[::2], amp=np.ones(len(f[::2])))
    for mode in range(3):
        window.cmb_mode.setCurrentIndex(mode)
        window.render_analysis()
        assert window.plot._has_data
    window.chk_filter.setChecked(True)
    window.sp_fhigh.setValue(30000)       # выше Найквиста для спектра — не падаем
    window.render_analysis()
    window.change_language("en")
    assert window.tabs.tabText(0) == tr("tab_measure") and "Measurement" in window.tabs.tabText(0)


def test_tl_without_reference_shows_hint(window):
    f = np.arange(0, 1000.0)
    window._add_measurement(Measurement(name="A", freq=f, amp=np.ones_like(f)))
    window.cmb_mode.setCurrentIndex(1)
    window.render_analysis()
    assert not window.plot._has_data
