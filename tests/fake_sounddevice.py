"""Тестовая подмена sounddevice: «петля» динамик -> микрофон, без реального оборудования."""
import threading
import time

import numpy as np


class CallbackStop(Exception):
    pass


class PortAudioError(Exception):
    pass


class Stream:
    def __init__(self, samplerate, device, channels, dtype, callback, finished_callback=None):
        self.cb, self.fin, self.block = callback, finished_callback, 1024
        self.fs = samplerate
        self._thread = None
        self._stop = False

    def __enter__(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *a):
        self._stop = True
        self._thread.join()

    def _run(self):
        try:
            while not self._stop:
                indata = np.zeros((self.block, 1), dtype="float32")
                outdata = np.zeros((self.block, 1), dtype="float32")
                try:
                    self.cb(indata, outdata, self.block, None, None)
                except CallbackStop:
                    break
                time.sleep(self.block / self.fs / 20)   # ускоренное «реальное время»
        finally:
            if self.fin:
                self.fin()


class _Default:
    device = (0, 1)


default = _Default()


def query_devices(device=None):
    devs = [{"name": "Fake Mic", "hostapi": 0, "max_input_channels": 1, "max_output_channels": 0,
             "default_samplerate": 44100.0},
            {"name": "Fake Speaker", "hostapi": 0, "max_input_channels": 0, "max_output_channels": 2,
             "default_samplerate": 44100.0}]
    return devs if device is None else devs[device]


def query_hostapis():
    return [{"name": "FakeAPI"}]


def check_input_settings(**kw):
    pass


check_output_settings = check_input_settings
