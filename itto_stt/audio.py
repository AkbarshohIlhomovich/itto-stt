"""Audio loading: any format ffmpeg reads (Telegram .ogg/opus, mp3, m4a, ...) -> 16 kHz mono float32."""
from __future__ import annotations

import array
import shutil
import subprocess
import sys
import wave
from pathlib import Path

RATE = 16000


def ffmpeg_exe() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # optional: pip install itto-stt[ffmpeg]
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _wav(path: Path) -> bytes | None:
    try:
        with wave.open(str(path)) as w:
            if w.getsampwidth() != 2 or w.getframerate() != RATE:
                return None
            raw = w.readframes(w.getnframes())
            ch = w.getnchannels()
    except (wave.Error, EOFError):
        return None
    s = array.array("h", raw)
    if sys.byteorder == "big":
        s.byteswap()
    f = array.array("f", (s[i] / 32768.0 for i in range(0, len(s), ch)))
    return f.tobytes()


def load(path: str | Path) -> bytes:
    """Returns float32 little-endian PCM bytes, mono, 16 kHz."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix.lower() == ".wav":
        pcm = _wav(path)
        if pcm is not None:
            return pcm
    exe = ffmpeg_exe()
    if exe is None:
        raise RuntimeError("ffmpeg not found: install it or `pip install imageio-ffmpeg`")
    r = subprocess.run([exe, "-nostdin", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
                        "-ar", str(RATE), "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg: {r.stderr.decode(errors='replace').strip()[:300]}")
    return r.stdout
