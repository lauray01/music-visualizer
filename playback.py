from threading import Event

import numpy as np
import sounddevice as sd
from PySide6.QtCore import QThread, Signal


class PlaybackWorker(QThread):
    audio_block = Signal(float, object)
    failed = Signal(str)
    warning = Signal(str)

    def __init__(self, samples: np.ndarray, sample_rate: int):
        super().__init__()
        self.samples = samples
        self.sample_rate = sample_rate
        self._paused = Event()
        self._stop_requested = Event()

    def set_paused(self, paused: bool):
        if paused:
            self._paused.set()
        else:
            self._paused.clear()

    def stop_playback(self):
        self._stop_requested.set()
        self._paused.clear()

    def run(self):
        position = 0
        finished = Event()

        def callback(outdata, frames, *callback_info):
            nonlocal position

            try:
                if callback_info[1]:
                    self.warning.emit(f"Audio output status: {callback_info[1]}")
                if self._stop_requested.is_set():
                    outdata.fill(0)
                    finished.set()
                    raise sd.CallbackStop
                if self._paused.is_set():
                    outdata.fill(0)
                    return

                end = min(position + frames, self.samples.size)
                audio_block = self.samples[position:end]
                count = audio_block.size
                if count:
                    outdata[:count, :] = audio_block[:, np.newaxis]
                    self.audio_block.emit(end / self.sample_rate, audio_block)
                if count < frames:
                    outdata[count:, :].fill(0)
                position = end

                if position >= self.samples.size:
                    finished.set()
                    raise sd.CallbackStop
            except sd.CallbackStop:
                raise
            except Exception as error:
                finished.set()
                self.failed.emit(str(error))
                raise sd.CallbackAbort

        try:
            output_device = sd.query_devices(kind="output")
            channels = 2 if output_device["max_output_channels"] >= 2 else 1
            with sd.OutputStream(
                samplerate=self.sample_rate,
                channels=channels,
                dtype="float32",
                blocksize=2048,
                callback=callback,
            ):
                finished.wait()
        except Exception as error:
            self.failed.emit(str(error))
