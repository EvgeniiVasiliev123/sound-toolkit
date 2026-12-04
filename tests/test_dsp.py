import numpy as np
import pytest
from scipy.io import wavfile

from sound_toolkit import dsp


def test_spectrum_peak_at_tone_frequency():
    fs = 44100
    t = np.arange(fs) / fs
    f, a = dsp.signal_spectrum(np.sin(2 * np.pi * 1000 * t), fs)
    assert abs(f[a.argmax()] - 1000) < 2
    assert len(f) == len(a) == 32768


def test_time_filter_keeps_only_the_band():
    fs = 44100
    t = np.arange(fs) / fs
    x = np.sin(2 * np.pi * 8000 * t) + np.sin(2 * np.pi * 500 * t)
    y = dsp.filter_bandpass_time(x, fs, 200, 2000, 4)
    f, a = dsp.signal_spectrum(y, fs)
    assert abs(f[a.argmax()] - 500) < 3


def test_filter_validation():
    with pytest.raises(dsp.ToolkitError) as e:
        dsp.filter_bandpass_time(np.zeros(100), 8000, 200, 5000, 4)
    assert e.value.key == "err_filter_nyquist"
    with pytest.raises(dsp.ToolkitError):
        dsp.filter_response(np.array([1.0]), 500, 100, 4)


def test_filter_response_is_unity_in_band():
    h = dsp.filter_response(np.array([0.0, 1000.0, 20000.0]), 200, 2700, 4)
    assert h[0] == 0 and h[1] > 0.99 and h[2] < 0.01


def test_tl_zero_db_for_equal_spectra_and_interpolation():
    f = np.linspace(0, 1000, 101)
    a = np.ones_like(f) * 2
    tl, interp = dsp.transmission_loss(f, a, f, a)
    assert np.allclose(tl, 0) and not interp
    tl, interp = dsp.transmission_loss(f, a, f[::2], a[::2] * 2)
    assert interp and np.isclose(np.nanmean(tl), -6.02, atol=0.05)
    with pytest.raises(dsp.ToolkitError):
        dsp.transmission_loss(f, a, f + 5000, a)


def test_read_text_formats(tmp_path):
    p1 = tmp_path / "old.txt"      # формат первой версии: np.savetxt с «# » в заголовке
    p1.write_text("# Frequency (Hz), Amplitude\n0.0 1.5\n10.0 2.5\n20.0 3.5\n")
    p2 = tmp_path / "amplitudes_sweep.txt"
    p2.write_text("Frequency (Hz), Amplitude\n\n100.0, 5\n200.0, 7\n")
    assert dsp.read_spectrum_txt(str(p1))[1].tolist() == [1.5, 2.5, 3.5]
    assert dsp.read_spectrum_txt(str(p2))[0].tolist() == [100.0, 200.0]
    bad = tmp_path / "bad.txt"
    bad.write_text("hello world\n")
    with pytest.raises(dsp.ToolkitError) as e:
        dsp.load_measurement(str(bad))
    assert e.value.key == "err_file_format"
    with pytest.raises(dsp.ToolkitError):
        dsp.load_measurement(str(tmp_path / "nope.wav"))


def test_wav_int16_is_normalised_and_filter_cache(tmp_path):
    fs = 8000
    t = np.arange(fs) / fs
    path = tmp_path / "a.wav"
    wavfile.write(str(path), fs, (np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16))
    m = dsp.load_measurement(str(path))
    assert m.kind == "wav" and np.max(np.abs(m.samples)) <= 1.0
    f, a = m.spectrum({"f_low": 100, "f_high": 1000, "order": 4})
    assert abs(f[a.argmax()] - 440) < 3


def test_decimate_keeps_peak():
    x = np.arange(100000.0)
    y = np.zeros_like(x)
    y[54321] = 5
    xd, yd = dsp.decimate_minmax(x, y, 1000)
    assert len(xd) <= 1100 and yd.max() == 5


def test_significant_range():
    f = np.arange(0, 5000.0)
    a = np.exp(-((f - 1000) / 100) ** 2)
    lo, hi = dsp.significant_range(f, a)
    assert 800 < lo < 1000 < hi < 1200
