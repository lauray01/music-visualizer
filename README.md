# music-visualizer
Using python we visualize sounds

Use virtual environment .\.venv\Scripts\Activate.ps1

The app loads its Qt stylesheet from `style.qss` next to `demo.py`. Keep this
file alongside the application when running or packaging it.

Choose an audio file and select **Start Analysis**. The app loads and analyzes
the track in a worker thread, then opens a Matplotlib analysis window. Use
**Play**, **Pause**, and **Stop** there to play the track and follow its
spectrogram and live frequency spectrum. FFmpeg and ffprobe must be available
on `PATH` for MP3, OGG, M4A, and AAC files; WAV, FLAC, and AIFF do not require
them.
