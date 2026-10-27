import os, sys, stat, shutil, subprocess, threading, traceback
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
from PySide6.QtCore import QTimer
# button, file selector, messages

from utils import ensure_ffmpeg
import analyze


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
        self.setStyleSheet("""
            QMainWindow {
                background: #101719;
            }
            QMenuBar {
                background: #101719;
                color: #d9e7e5;
                padding: 6px 10px;
            }
            QMenuBar::item:selected, QMenu::item:selected {
                background: #1d3839;
                color: #7de2d1;
            }
            QMenu {
                background: #172326;
                color: #d9e7e5;
                border: 1px solid #2b4447;
                padding: 6px;
            }
            QLabel#eyebrow {
                color: #7de2d1;
                font-size: 11px;
                font-weight: 700;
            }
            QLabel#title {
                color: #f0f7f5;
                font-size: 28px;
                font-weight: 700;
            }
            QLabel#subtitle, QLabel#field_label {
                color: #91a8a7;
                font-size: 13px;
            }
            QLineEdit, QTextEdit {
                background: #172326;
                color: #e8f3f1;
                border: 1px solid #2b4447;
                border-radius: 8px;
                padding: 10px;
                selection-background-color: #2d817b;
            }
            QLineEdit:focus, QTextEdit:focus {
                border: 1px solid #55c9b9;
            }
            QPushButton {
                background: #55c9b9;
                color: #0c1b1c;
                border: none;
                border-radius: 8px;
                padding: 10px 18px;
                font-weight: 700;
            }
            QPushButton:hover {
                background: #7de2d1;
            }
            QPushButton:pressed {
                background: #3ba99d;
            }
        """)
        self._build_menu()
        self._build_ui()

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
        browse_button = QPushButton("Browse")
        browse_button.clicked.connect(self._choose_file)
        file_row.addWidget(file_label)
        file_row.addWidget(self.path_var)
        file_row.addWidget(browse_button)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlaceholderText("Analysis messages will appear here...")

        layout.addLayout(file_row)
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
        if ensure_ffmpeg(path):
            self.path_var.setText(path)

    def _log(self, msg: str):
        self.log_box.append(msg)

    def _log_async(self, msg: str):
        QTimer.singleShot(0, lambda: self._log(msg))

    def _on_create(self):
        path = self.path_var.text().strip()
        if not path:
            QMessageBox.warning(self, "Missing file", "Choose an audio file first.")
            return
        p = Path(path)

        def worker():
            try:
                self._log_async("- Running...")
                analyze(p, log_cb=self._log_async)
                self._log_async("- Done.")
            except Exception as e:
                tb = "".join(traceback.format_exception(e))
                def show_err():
                    self._log(f"! Error:\n{tb}")
                    QMessageBox.critical(self, "Error", str(e))
                QTimer.singleShot(0, show_err)

        threading.Thread(target=worker, daemon=True).start()

if __name__ == "__main__":
    app = QApplication([])
    window = App()
    window.show()
    app.exec()
