"""Логика измерения проверяется на подмене звуковой карты (без реального оборудования)."""
import threading

import numpy as np
import pytest

pytest.importorskip("PyQt5")
import fake_sounddevice as fake
from sound_toolkit import audio


@pytest.fixture(autouse=True)
def fake_audio(monkeypatch):
    monkeypatch.setattr(audio, "sd", fake)


def make_worker(tmp_path, **over):
    params = {"type": "sin", "duration": 0.3, "sample_rate": 8000, "cycles": 2,
              "cycles_pause": 0.0, "amplitude": 1.0, "freq": 1000.0}
    params.update(over)
    w = audio.MeasurementWorker(params, 0, 1, str(tmp_path), ("Mic", "Speaker"))
    log = {"done": [], "failed": [], "cancelled": [], "progress": []}
    w.done.connect(log["done"].append)
    w.failed.connect(lambda k, p: log["failed"].append(k))
    w.cancelled.connect(lambda: log["cancelled"].append(1))
    w.progress.connect(lambda f, i: log["progress"].append(f))
    return w, log


def test_play_record_returns_requested_length():
    sig = np.ones(3000)
    rec = audio.play_record(sig, 8000, 0, 1, threading.Event())
    assert len(rec) == 3000


def test_single_tone_measurement_saves_files(tmp_path):
    w, log = make_worker(tmp_path)
    w.run()
    assert not log["failed"] and len(log["done"]) == 1
    res = log["done"][0]
    from pathlib import Path
    folder = Path(res.path)
    names = {p.name for p in folder.iterdir()}
    assert {"parameters.txt", "generated_signal.wav", "signal_generated.txt",
            "recorded_signal_0.wav", "recorded_signal_1.wav", "signal_recorded_avg.txt"} <= names
    assert log["progress"] and max(log["progress"]) <= 1.0


def test_sweep_measurement_collects_every_frequency(tmp_path):
    w, log = make_worker(tmp_path, type="sweep", f_start=500.0, f_end=700.0, f_step=100.0,
                         **{"sweep pause": 0.0}, cycles=1)
    w.run()
    res = log["done"][0]
    assert res.is_sweep and res.freq.tolist() == [500.0, 600.0, 700.0]
    from pathlib import Path
    assert (Path(res.path) / "amplitudes_sweep.txt").exists()


def test_cancel_before_any_data_reports_cancelled(tmp_path):
    w, log = make_worker(tmp_path)
    w.cancel()
    w.run()
    assert log["cancelled"] and not log["done"]


def test_cancel_keeps_partial_sweep(tmp_path):
    w, log = make_worker(tmp_path, type="sweep", f_start=500.0, f_end=900.0, f_step=100.0,
                         **{"sweep pause": 0.0}, cycles=1)
    w.preview.connect(lambda f, a, p: w.cancel() if len(f) == 2 else None)
    w.run()
    res = log["done"][0]
    assert res.partial and len(res.freq) == 2


def test_failure_on_audio_error(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise fake.PortAudioError("device unplugged")
    monkeypatch.setattr(fake, "Stream", boom)
    w, log = make_worker(tmp_path)
    w.run()
    assert log["failed"] == ["err_audio"]
