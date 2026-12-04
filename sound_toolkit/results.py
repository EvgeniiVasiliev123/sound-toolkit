"""Сохранение результатов измерения на диск (формат совместим с первой версией программы)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from . import __version__, dsp

STAMP = "%Y-%m-%d-%H-%M-%S"


def make_run_dir(base_dir: str, started) -> Path:
    base = Path(base_dir) / "recordings"
    path = base / started.strftime(STAMP)
    suffix = 1
    while path.exists():
        suffix += 1
        path = base / f"{started.strftime(STAMP)}_{suffix}"
    path.mkdir(parents=True)
    return path


def save_result(res, base_dir: str, device_names: tuple) -> Path:
    path = make_run_dir(base_dir, res.started)
    p = res.params
    fs = p["sample_rate"]

    with open(path / "parameters.txt", "w", encoding="utf-8") as f:
        f.write("Simultaneous generation and recording of sound signals. \n\n")
        f.write("Parameters of the generated signal: \n")
        for key, value in p.items():
            f.write(f"{key}: {value}\n")
        f.write("\nAll frequencies are given in Hz and all time measures are in seconds. \n\n")
        f.write(f"Input device: {device_names[0]}\nOutput device: {device_names[1]}\n")
        f.write(f"Sound Toolkit version: {__version__}\n")
        f.write(f"Recording started at {res.started.strftime(STAMP)} "
                f"and ended at {res.ended.strftime(STAMP)}.\n")
        if res.partial:
            f.write("The measurement was stopped by the user: data are partial.\n")
        if res.clipped:
            f.write("Warning: input signal clipping was detected.\n")

    if res.is_sweep:
        with open(path / "amplitudes_sweep.txt", "w", encoding="utf-8") as f:
            f.write("Frequency (Hz), Amplitude\n\n")
            for fr, am in zip(res.freq, res.amp):
                f.write(f"{fr}, {am}\n")
    else:
        wavfile.write(str(path / "generated_signal.wav"), fs, res.generated.astype(np.float32))
        gen_f, gen_a = dsp.signal_spectrum(res.generated, fs)
        np.savetxt(path / "signal_generated.txt", np.c_[gen_f, gen_a],
                   header="Frequency (Hz), Amplitude")
        for i, rec in enumerate(res.recorded):
            wavfile.write(str(path / f"recorded_signal_{i}.wav"), fs, rec.astype(np.float32))
        np.savetxt(path / "signal_recorded_avg.txt", np.c_[res.freq, res.amp],
                   header="Frequency (Hz), Amplitude")
    return path


def main_data_file(path: str, is_sweep: bool) -> str:
    return str(Path(path) / ("amplitudes_sweep.txt" if is_sweep else "signal_recorded_avg.txt"))
