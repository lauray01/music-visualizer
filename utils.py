import os, sys, stat, shutil, subprocess, threading, traceback
from pathlib import Path

# ---------- FFmpeg discovery (for MP3/OGG/M4A via audioread) ----------

FFMPEG_REQUIRED_EXTENSIONS = {".mp3", ".ogg", ".m4a", ".aac"}


def _bundle_dir() -> Path:
    if getattr(sys, "_MEIPASS", None):  # PyInstaller onefile/onedir
        return Path(sys._MEIPASS)
    if getattr(sys, "frozen", False):   # other freezers
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent  # running from source

def ensure_ffmpeg(log=print) -> bool:
    """Try to make ffmpeg/ffprobe available on PATH; return True if usable."""
    IS_WIN = (os.name == "nt")
    IS_MAC = (sys.platform == "darwin")

    ffm = "ffmpeg.exe" if IS_WIN else "ffmpeg"
    ffp = "ffprobe.exe" if IS_WIN else "ffprobe"

    # Candidate dirs: next to script/exe, its parent, macOS Resources
    dirs = []
    bd = _bundle_dir()
    dirs += [bd, bd.parent]
    if IS_MAC:
        dirs.append(bd.parent.parent / "Resources")

    # If both binaries live in any candidate dir, prepend it to PATH
    for d in dirs:
        f1, f2 = d / ffm, d / ffp
        if f1.exists() and f2.exists():
            for p in (f1, f2):
                try:
                    mode = os.stat(p).st_mode
                    if not (mode & stat.S_IXUSR):
                        os.chmod(p, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                except Exception:
                    pass
            os.environ["PATH"] = str(d) + os.pathsep + os.environ.get("PATH", "")
            break

    def _ok(cmd):
        try:
            result = subprocess.run(
                [cmd, "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=3,
            )
            return result.returncode == 0
        except Exception:
            return False

    has = _ok("ffmpeg") and _ok("ffprobe")
    if has:
        log("[✓] FFmpeg detected.")
    else:
        log("[!] FFmpeg not found; MP3/OGG/M4A decoding may fail. Install FFmpeg or place ffmpeg/ffprobe next to this script.")
    return has