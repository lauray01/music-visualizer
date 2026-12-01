from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np
from PySide6.QtCore import QThread, Signal

from utils import FFMPEG_REQUIRED_EXTENSIONS, ensure_ffmpeg


# ---------- Analysis ----------


@dataclass(frozen=True)
class AudioAnalysis:
    samples: np.ndarray
    sample_rate: int
    spectrogram_db: np.ndarray
    frequencies: np.ndarray
    times: np.ndarray


def analyze(audio_path: Path, log_cb=print) -> AudioAnalysis:
    audio_path = audio_path.expanduser().resolve(strict=True)
    if audio_path.suffix.lower() in FFMPEG_REQUIRED_EXTENSIONS and not ensure_ffmpeg(log_cb):
        raise RuntimeError("FFmpeg and ffprobe are required to decode this audio format.")

    log_cb(f"[i] Loading audio: {audio_path}")
    samples, sample_rate = librosa.load(str(audio_path), sr=None, mono=True)
    if samples.size == 0:
        raise ValueError("The selected audio file contains no audio samples.")

    n_fft = 2048
    hop_length = 512
    stft = np.abs(librosa.stft(samples, n_fft=n_fft, hop_length=hop_length))
    spectrogram_db = librosa.amplitude_to_db(stft, ref=np.max)
    frequencies = librosa.fft_frequencies(sr=sample_rate, n_fft=n_fft)
    times = librosa.frames_to_time(
        np.arange(spectrogram_db.shape[1]),
        sr=sample_rate,
        hop_length=hop_length,
    )
    log_cb("[i] Analysis ready.")
    return AudioAnalysis(samples, sample_rate, spectrogram_db, frequencies, times)


class AnalysisWorker(QThread):
    analysis_ready = Signal(object)
    message = Signal(str)
    failed = Signal(str)

    def __init__(self, audio_path: Path):
        super().__init__()
        self.audio_path = audio_path

    def run(self):
        try:
            result = analyze(self.audio_path, log_cb=self.message.emit)
        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.analysis_ready.emit(result)


