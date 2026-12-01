import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QFileDialog,
    QWidget,
    QMessageBox,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
)

from analyze import AnalysisWorker, AudioAnalysis
from analysis_window import AnalysisWindow
from utils import FFMPEG_REQUIRED_EXTENSIONS, ensure_ffmpeg


APP_TITLE = "UP Audio Visualizer"
ABOUT_TEXT = (
    "UP Audio Visualizer\n"
)

AUDIO_FILTERS = [
    ("Audio files", "*.wav *.flac *.mp3 *.ogg *.m4a *.aac *.aiff *.aif *.aifc"),
    ("All files", "*.*"),
]

# ---------- UI ----------
class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(860, 520)
        self.setMinimumSize(680, 420)
        if getattr(sys, "_MEIPASS", None):
            style_dir = Path(sys._MEIPASS)
        elif getattr(sys, "frozen", False):
            style_dir = Path(sys.executable).resolve().parent
        else:
            style_dir = Path(__file__).resolve().parent
        self.setStyleSheet((style_dir / "style.qss").read_text(encoding="utf-8"))
        self._build_menu()
        self._build_ui()
        self._analysis_worker: AnalysisWorker | None = None
        self._analysis_window: AnalysisWindow | None = None
        self._selected_path: Path | None = None
        self._can_analyze = False

    def _build_menu(self):
        help_menu = self.menuBar().addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self._show_about)

    def _show_about(self):
        QMessageBox.about(self, "About", ABOUT_TEXT)

    def _build_ui(self):
        frame = QWidget(self)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(34, 28, 34, 34)
        layout.setSpacing(14)

        eyebrow = QLabel("AUDIO WORKSPACE")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("UP Audio Visualizer")
        title.setObjectName("title")
        subtitle = QLabel("Choose a track to begin exploring its shape and energy.")
        subtitle.setObjectName("subtitle")
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(14)

        file_row = QHBoxLayout()
        file_row.setSpacing(10)
        file_label = QLabel("AUDIO FILE")
        file_label.setObjectName("field_label")
        self.path_var = QLineEdit()
        self.path_var.setPlaceholderText("Choose a WAV, MP3, FLAC or OGG file")
        self.path_var.setReadOnly(True)
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self._choose_file)
        self.browse_button = browse_button
        file_row.addWidget(file_label)
        file_row.addWidget(self.path_var)
        file_row.addWidget(browse_button)

        self.start_button = QPushButton("Start Analysis")
        self.start_button.setVisible(False)
        self.start_button.clicked.connect(self._on_start_analysis)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlaceholderText("Analysis messages will appear here...")

        layout.addLayout(file_row)
        layout.addWidget(self.start_button)
        layout.addSpacing(4)
        layout.addWidget(self.log_box)
        self.setCentralWidget(frame)

    def _choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose an audio file",
            "",
            "Audio files (*.wav *.flac *.mp3 *.ogg *.m4a *.aac *.aiff *.aif *.aifc);;All files (*)",
        )
        if path:
            self.path_var.setText(path)
            self._selected_path = Path(path)
            needs_ffmpeg = self._selected_path.suffix.lower() in FFMPEG_REQUIRED_EXTENSIONS
            self._can_analyze = not needs_ffmpeg or ensure_ffmpeg(self._log)
            if not needs_ffmpeg:
                self._log("[i] This audio format does not require FFmpeg.")
            self.start_button.setVisible(self._can_analyze)
            self.start_button.setEnabled(self._can_analyze)

    def _log(self, msg: str):
        self.log_box.append(msg)

    def _on_start_analysis(self):
        if self._selected_path is None or not self._can_analyze:
            return
        if self._analysis_worker is not None and self._analysis_worker.isRunning():
            return

        self.start_button.setEnabled(False)
        self.start_button.setText("Analyzing...")
        self.browse_button.setEnabled(False)
        self._analysis_worker = AnalysisWorker(self._selected_path)
        self._analysis_worker.message.connect(self._log)
        self._analysis_worker.analysis_ready.connect(self._show_analysis)
        self._analysis_worker.failed.connect(self._analysis_failed)
        self._analysis_worker.finished.connect(self._analysis_finished)
        self._analysis_worker.finished.connect(self._analysis_worker.deleteLater)
        self._analysis_worker.start()

    def _show_analysis(self, result: AudioAnalysis):
        if self._analysis_window is not None:
            self._analysis_window.close()
        self._analysis_window = AnalysisWindow(self._selected_path, result)
        self._analysis_window.show()
        self._analysis_window.raise_()
        self._analysis_window.activateWindow()
        self._log("[i] Analysis window ready. Press Play to start the track.")

    def _analysis_failed(self, message: str):
        self._log(f"[!] Analysis failed: {message}")
        QMessageBox.critical(self, "Analysis failed", message)

    def _analysis_finished(self):
        self.start_button.setText("Start Analysis")
        self.start_button.setEnabled(self._can_analyze)
        self.browse_button.setEnabled(True)
        self._analysis_worker = None

if __name__ == "__main__":
    app = QApplication([])
    window = App()
    window.show()
    app.exec()
