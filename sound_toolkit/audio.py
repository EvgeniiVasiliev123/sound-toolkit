"""Звуковая карта: список устройств, одновременные воспроизведение/запись, индикатор уровня."""
from __future__ import annotations

import datetime
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

import numpy as np
from PyQt5 import QtCore

from . import dsp, results
from .dsp import ToolkitError

try:
    import sounddevice as sd
    SD_ERROR = ""
except Exception as exc:  # ImportError, либо OSError, если не найден PortAudio
    sd = None
    SD_ERROR = str(exc)


class Cancelled(Exception):
    pass


@dataclass
class Device:
    index: int
    name: str
    label: str


def require_audio():
    if sd is None:
        raise ToolkitError("err_no_audio_lib", detail=SD_ERROR)


def list_devices(all_apis: bool = False):
    """Возвращает (входы, выходы, индекс_входа_по_умолчанию, индекс_выхода_по_умолчанию)."""
    require_audio()
    devices = sd.query_devices()
    apis = sd.query_hostapis()
    default_in, default_out = -1, -1
    try:
        default_in, default_out = sd.default.device
    except Exception:
        pass
    api_filter = None
    if not all_apis:
        for idx in (default_in, default_out):
            if isinstance(idx, int) and idx >= 0:
                api_filter = devices[idx]["hostapi"]
                break

    def make(index, d):
        label = d["name"] if api_filter is not None else f"{d['name']} ({apis[d['hostapi']]['name']})"
        return Device(index, d["name"], label)

    inputs, outputs = [], []
    for i, d in enumerate(devices):
        if api_filter is not None and d["hostapi"] != api_filter:
            continue
        if d["max_input_channels"] > 0:
            inputs.append(make(i, d))
        if d["max_output_channels"] > 0:
            outputs.append(make(i, d))
    return inputs, outputs, default_in, default_out


def reinitialize():
    """Заставляет PortAudio заново увидеть подключённые/отключённые устройства."""
    require_audio()
    try:
        sd._terminate()
        sd._initialize()
    except Exception:
        pass


def check_devices(input_dev: int, output_dev: int, fs: int):
    require_audio()
    try:
        sd.check_input_settings(device=input_dev, channels=1, samplerate=fs, dtype="float32")
        sd.check_output_settings(device=output_dev, channels=1, samplerate=fs, dtype="float32")
    except Exception as exc:
        raise ToolkitError("err_audio_settings", detail=str(exc))


# --------------------------------------------------------------------------
# Проверка микрофона (только вход, ничего не воспроизводится)
# --------------------------------------------------------------------------
class LevelMonitor:
    def __init__(self, device: int, samplerate: int = 44100):
        require_audio()
        self._peak = 0.0
        self._stream = sd.InputStream(device=device, channels=1, samplerate=samplerate,
                                      dtype="float32", callback=self._callback)
        self._stream.start()

    def _callback(self, indata, frames, time_info, status):
        if frames:
            self._peak = max(self._peak, float(np.max(np.abs(indata))))

    def pop_peak(self) -> float:
        peak, self._peak = self._peak, 0.0
        return peak

    def stop(self):
        try:
            self._stream.stop()
            self._stream.close()
        except Exception:
            pass


# --------------------------------------------------------------------------
# Одновременные воспроизведение и запись
# --------------------------------------------------------------------------
def play_record(signal_out: np.ndarray, fs: int, input_dev: int, output_dev: int,
                stop: threading.Event, on_tick: Optional[Callable[[float], None]] = None,
                tick_period: float = 0.05) -> np.ndarray:
    """Проигрывает signal_out и пишет микрофон ровно столько же отсчётов."""
    require_audio()
    n = len(signal_out)
    out = np.asarray(signal_out, dtype="float32").reshape(-1, 1)
    rec = np.zeros((n, 1), dtype="float32")
    state = {"pos": 0, "peak": 0.0}
    finished = threading.Event()

    def callback(indata, outdata, frames, time_info, status):
        pos = state["pos"]
        end = min(pos + frames, n)
        k = end - pos
        if k > 0:
            outdata[:k] = out[pos:end]
            rec[pos:end] = indata[:k]
        if k < frames:
            outdata[max(k, 0):] = 0
        if frames:
            state["peak"] = max(state["peak"], float(np.max(np.abs(indata))))
        state["pos"] = end
        if end >= n:
            raise sd.CallbackStop

    try:
        with sd.Stream(samplerate=fs, device=(input_dev, output_dev), channels=(1, 1),
                       dtype="float32", callback=callback, finished_callback=finished.set):
            while not finished.is_set():
                if stop.is_set():
                    raise Cancelled
                if on_tick is not None:
                    peak, state["peak"] = state["peak"], 0.0
                    on_tick(peak)
                finished.wait(tick_period)
    except Cancelled:
        raise
    except ToolkitError:
        raise
    except Exception as exc:
        raise ToolkitError("err_audio", detail=str(exc))
    return rec[:, 0].astype(float)


# --------------------------------------------------------------------------
# Измерение целиком (в отдельном потоке, чтобы окно не зависало)
# --------------------------------------------------------------------------
@dataclass
class MeasurementResult:
    params: dict
    started: datetime.datetime
    ended: datetime.datetime
    freq: np.ndarray
    amp: np.ndarray
    is_sweep: bool
    generated: Optional[np.ndarray] = None
    recorded: List[np.ndarray] = field(default_factory=list)
    clipped: bool = False
    partial: bool = False
    path: str = ""

    @property
    def n_points(self) -> int:
        return len(self.freq) if self.is_sweep else len(self.recorded)


class MeasurementWorker(QtCore.QThread):
    progress = QtCore.pyqtSignal(float, dict)      # доля 0..1, описание шага
    level = QtCore.pyqtSignal(float)               # пик входного сигнала 0..1
    preview = QtCore.pyqtSignal(object, object, bool)   # частоты, амплитуды, «это точки свипа»
    done = QtCore.pyqtSignal(object)               # MeasurementResult
    failed = QtCore.pyqtSignal(str, dict)          # ключ ошибки, параметры
    cancelled = QtCore.pyqtSignal()

    def __init__(self, params: dict, input_dev: int, output_dev: int,
                 base_dir: str, device_names: tuple, parent=None):
        super().__init__(parent)
        self.params = dict(params)
        self.input_dev = input_dev
        self.output_dev = output_dev
        self.base_dir = base_dir
        self.device_names = device_names
        self._stop = threading.Event()
        self._clipped = False
        self._started = datetime.datetime.now()
        self._sweep_f: List[float] = []
        self._sweep_a: List[float] = []
        self._freq: Optional[np.ndarray] = None
        self._avg: Optional[np.ndarray] = None
        self._recs: List[np.ndarray] = []
        self._gen: Optional[np.ndarray] = None

    def cancel(self):
        self._stop.set()

    # ---- служебное ------------------------------------------------------
    def _plan(self):
        p = self.params
        if p["type"] == "sweep":
            freqs = list(np.arange(p["f_start"], p["f_end"] + 1e-9, p["f_step"]))
        else:
            freqs = [None]
        per_freq = p["cycles"] * p["duration"] + (p["cycles"] - 1) * p["cycles_pause"]
        total = len(freqs) * per_freq + (len(freqs) - 1) * p["sweep pause"] \
            if p["type"] == "sweep" else per_freq
        return freqs, max(total, 1e-6)

    def _emit_progress(self, t0, total, info):
        elapsed = time.monotonic() - t0
        info = dict(info, remaining=max(0.0, total - elapsed))
        self.progress.emit(min(elapsed / total, 0.999), info)

    def _pause(self, seconds, t0, total, info):
        end = time.monotonic() + seconds
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return
            if self._stop.is_set():
                raise Cancelled
            self._emit_progress(t0, total, info)
            self.level.emit(0.0)
            self._stop.wait(min(0.1, left))

    # ---- основной цикл --------------------------------------------------
    def run(self):
        try:
            self._measure()
            result = self._collect(partial=False)
        except Cancelled:
            result = self._collect(partial=True)
            if result is None:
                self.cancelled.emit()
                return
        except ToolkitError as exc:
            self.failed.emit(exc.key, exc.params)
            return
        except Exception as exc:
            self.failed.emit("err_audio", {"detail": str(exc)})
            return
        try:
            result.path = str(results.save_result(result, self.base_dir, self.device_names))
        except OSError as exc:
            self.failed.emit("err_save", {"detail": str(exc)})
            return
        self.done.emit(result)

    def _measure(self):
        p = self.params
        fs, cycles = p["sample_rate"], p["cycles"]
        n = int(round(fs * p["duration"]))
        timestamps = np.arange(n) / fs
        freqs, total = self._plan()
        is_sweep = p["type"] == "sweep"
        t0 = time.monotonic()

        for i, f in enumerate(freqs):
            wf = dict(p)
            if is_sweep:
                wf["freq"] = float(f)
            generated = dsp.waveform(timestamps, wf, "sin" if is_sweep else p["type"])
            spectra: List[np.ndarray] = []
            freq_axis = None
            for c in range(cycles):
                info = {"freq": f, "idx": i + 1, "n": len(freqs), "cycle": c + 1, "cycles": cycles}

                def tick(peak, info=info):
                    if peak >= 0.99:
                        self._clipped = True
                    self.level.emit(peak)
                    self._emit_progress(t0, total, info)

                rec = play_record(generated, fs, self.input_dev, self.output_dev,
                                  self._stop, on_tick=tick)
                freq_axis, amp = dsp.signal_spectrum(rec, fs)
                spectra.append(amp)
                if not is_sweep:
                    self._gen = generated
                    self._recs.append(rec)
                    self._freq = freq_axis
                    self._avg = np.mean(spectra, axis=0)
                    self.preview.emit(self._freq, self._avg, False)
                if c < cycles - 1:
                    self._pause(p["cycles_pause"], t0, total, info)
            if is_sweep:
                avg = np.mean(spectra, axis=0)
                idx = int(np.abs(freq_axis - f).argmin())
                self._sweep_f.append(float(f))
                self._sweep_a.append(float(avg[idx]))
                self.preview.emit(np.array(self._sweep_f), np.array(self._sweep_a), True)
                if i < len(freqs) - 1:
                    self._pause(p["sweep pause"], t0, total, info)
        self.progress.emit(1.0, {"remaining": 0.0, "finished": True})

    def _collect(self, partial: bool) -> Optional[MeasurementResult]:
        is_sweep = self.params["type"] == "sweep"
        if is_sweep:
            if not self._sweep_f:
                return None
            freq, amp = np.array(self._sweep_f), np.array(self._sweep_a)
        else:
            if not self._recs:
                return None
            freq, amp = self._freq, self._avg
        return MeasurementResult(
            params=self.params, started=self._started, ended=datetime.datetime.now(),
            freq=freq, amp=amp, is_sweep=is_sweep, generated=self._gen,
            recorded=list(self._recs), clipped=self._clipped, partial=partial)


def default_samplerate(device: int, fallback: int = 44100) -> int:
    try:
        return int(sd.query_devices(device)["default_samplerate"])
    except Exception:
        return fallback
