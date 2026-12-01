from pathlib import Path

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from analyze import AudioAnalysis
from playback import PlaybackWorker


class AnalysisWindow(QMainWindow):
    def __init__(self, audio_path: Path, analysis: AudioAnalysis):
        super().__init__()
        self.setWindowTitle(f"Analysis - {audio_path.name}")
        self.resize(1000, 760)
        self.analysis = analysis
        self._player: PlaybackWorker | None = None
        self._paused = False

        content = QWidget(self)
        layout = QVBoxLayout(content)
        self.figure = Figure(figsize=(10, 7))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.spectrogram_ax, self.spectrum_ax = self.figure.subplots(2, 1)

        duration = analysis.samples.size / analysis.sample_rate
        self.spectrogram_ax.imshow(
            analysis.spectrogram_db,
            origin="lower",
            aspect="auto",
            extent=(0, duration, 0, analysis.sample_rate / 2),
            cmap="magma",
            vmin=-80,
            vmax=0,
            interpolation="nearest",
        )
        self.spectrogram_ax.set_title("Spectrogram")
        self.spectrogram_ax.set_xlabel("Time (seconds)")
        self.spectrogram_ax.set_ylabel("Frequency (Hz)")
        self.playhead = self.spectrogram_ax.axvline(0, color="white", linewidth=1)
        self.figure.colorbar(
            self.spectrogram_ax.images[0],
            ax=self.spectrogram_ax,
            label="Level (dB)",
        )

        fft_size = 2048
        self.spectrum_frequencies = np.fft.rfftfreq(
            fft_size,
            d=1 / analysis.sample_rate,
        )
        self.spectrum_line, = self.spectrum_ax.plot(
            self.spectrum_frequencies[1:],
            np.full(self.spectrum_frequencies.size - 1, -100.0),
        )
        self.spectrum_ax.set_xscale("log")
        self.spectrum_ax.set_xlim(20, min(20000, analysis.sample_rate / 2))
        self.spectrum_ax.set_ylim(-100, 0)
        self.spectrum_ax.set_title("Live frequency spectrum")
        self.spectrum_ax.set_xlabel("Frequency (Hz)")
        self.spectrum_ax.set_ylabel("Level (dB)")
        self.figure.tight_layout()
        layout.addWidget(self.canvas)

        controls = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.stop_button = QPushButton("Stop")
        self.position_label = QLabel(f"0:00 / {self._format_time(duration)}")
        self.position_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.play_button.clicked.connect(self._toggle_playback)
        self.stop_button.clicked.connect(self._stop_playback)
        controls.addWidget(self.play_button)
        controls.addWidget(self.stop_button)
        controls.addWidget(self.position_label, 1)
        layout.addLayout(controls)
        self.setCentralWidget(content)

    @staticmethod
    def _format_time(seconds: float) -> str:
        total_seconds = int(seconds)
        return f"{total_seconds // 60}:{total_seconds % 60:02d}"

    def _toggle_playback(self):
        if self._player is None or not self._player.isRunning():
            self._player = PlaybackWorker(self.analysis.samples, self.analysis.sample_rate)
            self._player.audio_block.connect(self._on_audio_block)
            self._player.failed.connect(self._on_playback_failed)
            self._player.warning.connect(self._on_playback_warning)
            self._player.finished.connect(self._on_playback_finished)
            self._player.finished.connect(self._player.deleteLater)
            self._paused = False
            self.play_button.setText("Pause")
            self._player.start()
        elif self._paused:
            self._paused = False
            self._player.set_paused(False)
            self.play_button.setText("Pause")
        else:
            self._paused = True
            self._player.set_paused(True)
            self.play_button.setText("Resume")

    def _stop_playback(self):
        if self._player is not None and self._player.isRunning():
            self._player.stop_playback()
            self.play_button.setText("Stopping...")
            self.play_button.setEnabled(False)
        self.playhead.set_xdata((0, 0))
        self.position_label.setText(
            f"0:00 / {self._format_time(self.analysis.samples.size / self.analysis.sample_rate)}"
        )
        self.canvas.draw_idle()

    def _on_audio_block(self, position: float, audio_block: np.ndarray):
        self.playhead.set_xdata((position, position))
        self.position_label.setText(
            f"{self._format_time(position)} / "
            f"{self._format_time(self.analysis.samples.size / self.analysis.sample_rate)}"
        )

        fft_size = (self.spectrum_frequencies.size - 1) * 2
        window = np.zeros(fft_size, dtype=np.float32)
        count = min(audio_block.size, fft_size)
        window[-count:] = audio_block[-count:]
        amplitude = np.abs(np.fft.rfft(window * np.hanning(fft_size)))
        amplitude *= 2 / fft_size
        decibels = 20 * np.log10(np.maximum(amplitude, 1e-5))
        self.spectrum_line.set_ydata(decibels[1:])
        self.canvas.draw_idle()

    def _on_playback_failed(self, message: str):
        self.play_button.setText("Play")
        self._paused = False
        self.statusBar().showMessage(f"Playback error: {message}", 10000)

    def _on_playback_warning(self, message: str):
        self.statusBar().showMessage(message, 5000)

    def _on_playback_finished(self):
        self._player = None
        self._paused = False
        self.play_button.setText("Play")
        self.play_button.setEnabled(True)

    def closeEvent(self, event):
        if self._player is not None and self._player.isRunning():
            self._player.stop_playback()
            self._player.wait()
        super().closeEvent(event)
