"""Чистая математика: без Qt и без звуковой карты (легко тестировать).

Формат спектра сохранён из первой версии программы: амплитуда — модуль БПФ
сигнала, дополненного нулями до степени двойки, берётся первая половина.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from scipy import signal
from scipy.io import wavfile


class ToolkitError(Exception):
    """Ошибка с ключом перевода: интерфейс сам подставит текст на нужном языке."""

    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key = key
        self.params = params


# --------------------------------------------------------------------------
# Генерация и спектр
# --------------------------------------------------------------------------
def waveform(timestamps: np.ndarray, params: dict, signal_type: str) -> np.ndarray:
    amplitude = params.get("amplitude", 1.0)
    if signal_type == "sin":
        out = np.sin(2 * np.pi * params["freq"] * timestamps)
    elif signal_type == "chirp":
        out = signal.chirp(timestamps, f0=params["f_start"], f1=params["f_end"],
                           t1=params["duration"], method="linear", phi=-90)
    else:
        raise ToolkitError("err_signal_type", name=signal_type)
    return amplitude * out


def signal_spectrum(audio: np.ndarray, sample_rate: float):
    """Амплитудный спектр. Возвращает (частоты, амплитуды), по n_fft/2 точек."""
    n = len(audio)
    if n < 2:
        raise ToolkitError("err_signal_short")
    n_fft = 1 << (n - 1).bit_length()
    padded = np.zeros(n_fft)
    padded[:n] = audio
    amplitudes = np.abs(np.fft.rfft(padded)[: n_fft // 2])
    frequencies = np.arange(n_fft // 2) * sample_rate / n_fft
    return frequencies, amplitudes


# --------------------------------------------------------------------------
# Фильтр
# --------------------------------------------------------------------------
def _check_band(f_low: float, f_high: float, order: int, nyquist: Optional[float] = None):
    if not (0 < f_low < f_high):
        raise ToolkitError("err_filter_order_freq")
    if nyquist is not None and f_high >= nyquist:
        raise ToolkitError("err_filter_nyquist", nyq=nyquist)
    if order < 1:
        raise ToolkitError("err_filter_order")


def filter_bandpass_time(x: np.ndarray, sample_rate: float,
                         f_low: float, f_high: float, order: int) -> np.ndarray:
    """Полосовой фильтр Баттерворта для сигнала во времени."""
    _check_band(f_low, f_high, order, nyquist=sample_rate / 2)
    sos = signal.butter(order, [f_low, f_high], btype="band", fs=sample_rate, output="sos")
    return signal.sosfilt(sos, x)


def filter_response(freqs: np.ndarray, f_low: float, f_high: float, order: int) -> np.ndarray:
    """|H(f)| того же фильтра для готового спектра (на произвольной сетке частот)."""
    _check_band(f_low, f_high, order)
    z, p, k = signal.butter(order, [2 * np.pi * f_low, 2 * np.pi * f_high],
                            btype="band", analog=True, output="zpk")
    _, h = signal.freqs_zpk(z, p, k, worN=2 * np.pi * np.asarray(freqs, dtype=float))
    return np.abs(h)


# --------------------------------------------------------------------------
# Файлы
# --------------------------------------------------------------------------
def read_spectrum_txt(path: str):
    """Читает «частота, амплитуда» — и с пробелами, и с запятыми, пропуская заголовки."""
    rows = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                parts = [p for p in re.split(r"[\s,;]+", s) if p]
                if len(parts) < 2:
                    continue
                try:
                    rows.append((float(parts[0]), float(parts[1])))
                except ValueError:
                    continue
    except OSError as exc:
        raise ToolkitError("err_file_unreadable", file=os.path.basename(path), detail=str(exc))
    data = np.array(rows, dtype=float)
    if data.ndim != 2 or len(data) < 2:
        raise ToolkitError("err_file_format", file=os.path.basename(path))
    data = data[np.isfinite(data).all(axis=1)]
    if len(data) < 2:
        raise ToolkitError("err_file_format", file=os.path.basename(path))
    data = data[np.argsort(data[:, 0], kind="stable")]
    return data[:, 0], data[:, 1]


def read_wav(path: str):
    try:
        rate, data = wavfile.read(path)
    except Exception as exc:  # битый/нестандартный файл
        raise ToolkitError("err_file_unreadable", file=os.path.basename(path), detail=str(exc))
    if data.ndim == 2:
        data = data[:, 0]
    if np.issubdtype(data.dtype, np.integer):
        if data.dtype == np.uint8:
            x = (data.astype(float) - 128.0) / 128.0
        else:
            x = data.astype(float) / float(-np.iinfo(data.dtype).min)
    else:
        x = data.astype(float)
    if len(x) < 2:
        raise ToolkitError("err_file_format", file=os.path.basename(path))
    return int(rate), x


@dataclass
class Measurement:
    """Одно измерение в списке сравнения: wav-запись либо готовый спектр."""
    name: str
    path: str = ""
    kind: str = "spectrum"           # 'wav' | 'spectrum'
    rate: int = 0
    samples: Optional[np.ndarray] = None
    freq: Optional[np.ndarray] = None
    amp: Optional[np.ndarray] = None
    color: str = "#2563eb"
    _cache: dict = field(default_factory=dict, repr=False)

    def spectrum(self, filter_params: Optional[dict] = None):
        key = None if not filter_params else (
            filter_params["f_low"], filter_params["f_high"], filter_params["order"])
        if key in self._cache:
            return self._cache[key]
        if self.kind == "wav":
            x = self.samples
            if filter_params:
                x = filter_bandpass_time(x, self.rate, **filter_params)
            result = signal_spectrum(x, self.rate)
        else:
            amp = self.amp
            if filter_params:
                amp = amp * filter_response(self.freq, **filter_params)
            result = (self.freq, amp)
        self._cache[key] = result
        return result


def load_measurement(path: str) -> Measurement:
    if not os.path.isfile(path):
        raise ToolkitError("err_file_missing", file=path)
    base = os.path.basename(path)
    stem, ext = os.path.splitext(base)
    ext = ext.lower()
    if ext == ".wav":
        rate, x = read_wav(path)
        return Measurement(name=stem, path=path, kind="wav", rate=rate, samples=x)
    if ext in (".txt", ".csv", ".dat"):
        f, a = read_spectrum_txt(path)
        return Measurement(name=stem, path=path, kind="spectrum", freq=f, amp=a)
    raise ToolkitError("err_file_type", file=base)


# --------------------------------------------------------------------------
# Передаточные потери и подготовка к рисованию
# --------------------------------------------------------------------------
def transmission_loss(f_sig, a_sig, f_ref, a_ref):
    """TL = 20·lg(сигнал / эталон). Если сетки частот разные — эталон интерполируется."""
    interpolated = False
    if len(f_sig) == len(f_ref) and np.allclose(f_sig, f_ref):
        a_ref_on_grid = a_ref
    else:
        a_ref_on_grid = np.interp(f_sig, f_ref, a_ref, left=np.nan, right=np.nan)
        interpolated = True
        if np.all(np.isnan(a_ref_on_grid)):
            raise ToolkitError("err_no_overlap")
    with np.errstate(divide="ignore", invalid="ignore"):
        tl = 20 * np.log10(a_sig / a_ref_on_grid)
    tl = np.where(np.isfinite(tl), tl, np.nan)
    return tl, interpolated


def to_db(amplitudes: np.ndarray, reference: float) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        db = 20 * np.log10(amplitudes / reference)
    return np.where(np.isfinite(db), db, np.nan)


def significant_range(freq: np.ndarray, amp: np.ndarray, fraction: float = 0.02):
    """Диапазон частот, где амплитуда выше fraction от максимума (для авто-масштаба)."""
    if len(freq) < 3:
        return float(freq[0]), float(freq[-1])
    body = amp[1:]
    peak = np.nanmax(body) if len(body) else 0.0
    if not np.isfinite(peak) or peak <= 0:
        return float(freq[0]), float(freq[-1])
    idx = np.nonzero(body >= fraction * peak)[0] + 1
    return float(freq[idx[0]]), float(freq[idx[-1]])


def decimate_minmax(x: np.ndarray, y: np.ndarray, max_points: int):
    """Прореживание для рисования: в каждом блоке остаются минимум и максимум (пики не теряются)."""
    n = len(x)
    if n <= max_points or max_points < 4:
        return x, y
    blocks = max_points // 2
    k = n // blocks
    m = k * blocks
    yb = y[:m].reshape(blocks, k)
    offs = np.arange(blocks) * k
    i_min = np.argmin(np.where(np.isnan(yb), np.inf, yb), axis=1) + offs
    i_max = np.argmax(np.where(np.isnan(yb), -np.inf, yb), axis=1) + offs
    idx = np.sort(np.stack([i_min, i_max], axis=1), axis=1).ravel()
    if m < n:
        idx = np.append(idx, n - 1)
    return x[idx], y[idx]
