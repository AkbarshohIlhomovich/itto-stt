"""ctypes binding to libtinyasr (built from this repository's Rust sources)."""
from __future__ import annotations

import ctypes
import gzip
import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# language -> (model file, language code inside the model)
LANGUAGES = {
    "uz": ("uz", "uz-Latin-Russian"), "uz-latn": ("uz", "uz-Latn"), "uz-cyrl": ("uz", "uz-Cyrl"),
    "en": ("en-ru-uk", "en"), "ru": ("en-ru-uk", "ru"), "uk": ("en-ru-uk", "uk"),
    "es": ("en-es-it-pt", "es"), "it": ("en-es-it-pt", "it"), "pt": ("en-es-it-pt", "pt"),
    "fr": ("fr-de", "fr"), "de": ("fr-de", "de"),
    "pl": ("pl-cs-sk", "pl"), "cs": ("pl-cs-sk", "cs"), "sk": ("pl-cs-sk", "sk"),
    "tr": ("tr-az", "tr"), "az": ("tr-az", "az"),
    "ar": ("ar", "ar"), "fa": ("en-fa", "fa"), "km": ("en-km", "km"),
    "hi": ("hi-mr-ur", "hi"), "mr": ("hi-mr-ur", "mr"), "ur": ("hi-mr-ur", "ur"),
    "id": ("id-ms", "id"), "ms": ("id-ms", "ms"),
    "zh": ("zh", "zh-Hans"), "zh-hant": ("zh", "zh-Hant"),
}


def _find(env: str, candidates: list[Path], what: str) -> Path:
    if os.environ.get(env):
        return Path(os.environ[env])
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError(f"{what} not found; build it (scripts/build.sh) or set {env}")


def library_path() -> Path:
    return _find("ITTO_STT_LIB", [Path(__file__).parent / "libtinyasr.so",
                                  ROOT / "target/release/libtinyasr.so",
                                  ROOT / "target/release/libtinyasr.dylib"], "libtinyasr")


def models_dir() -> Path:
    return _find("ITTO_STT_MODELS", [ROOT / "models", Path(__file__).parent / "models"], "models/")


def _read(path: Path) -> bytes:
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == ".gz" else data


_lib = None


def _load_lib():
    global _lib
    if _lib is not None:
        return _lib
    L = ctypes.CDLL(str(library_path()))
    vp, sz, cp, u32 = ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_uint32
    L.tinyasr_version.restype = u32
    L.tinyasr_load.restype = vp
    L.tinyasr_load.argtypes = [cp, sz, cp, sz, cp, sz]
    L.tinyasr_free.argtypes = [vp]
    L.tinyasr_set_threads.argtypes = [vp, u32]
    L.tinyasr_lang_count.restype = u32
    L.tinyasr_lang_count.argtypes = [vp]
    L.tinyasr_lang.restype = cp
    L.tinyasr_lang.argtypes = [vp, u32]
    L.tinyasr_file_new.restype = vp
    L.tinyasr_file_new.argtypes = [vp, ctypes.POINTER(ctypes.c_float), sz, cp, u32]
    L.tinyasr_file_next.restype = cp
    L.tinyasr_file_next.argtypes = [vp]
    L.tinyasr_file_lang.restype = cp
    L.tinyasr_file_lang.argtypes = [vp]
    L.tinyasr_file_free.argtypes = [vp]
    _lib = L
    return L


@dataclass
class Word:
    text: str
    start: float
    end: float


class Model:
    """One loaded model file (e.g. ``uz`` or ``en-ru-uk``). Thread-safe: calls are serialized."""

    def __init__(self, name: str = "uz", threads: int | None = None):
        L = _load_lib()
        p = Path(name)
        if not p.exists():
            d = models_dir()
            p = next((d / f for f in (f"{name}.tzf", f"{name}.tzf.gz") if (d / f).exists()), None)
            if p is None:
                raise FileNotFoundError(f"model '{name}' not in {d}")
        d = p.parent
        vad_p = next((d / f for f in ("silero_vad.onnx", "silero_vad.onnx.gz") if (d / f).exists()), None)
        if vad_p is None:
            raise FileNotFoundError(f"silero_vad.onnx(.gz) not in {d}")
        asr, vad = _read(p), _read(vad_p)
        err = ctypes.create_string_buffer(512)
        self._m = L.tinyasr_load(asr, len(asr), vad, len(vad), err, 512)
        if not self._m:
            raise RuntimeError(err.value.decode(errors="replace"))
        L.tinyasr_set_threads(self._m, threads or min(4, os.cpu_count() or 1))
        self.name = p.name.split(".")[0]
        self.languages = [L.tinyasr_lang(self._m, i).decode() for i in range(L.tinyasr_lang_count(self._m))]
        self._lock = threading.Lock()

    def words(self, pcm, lang: str | None = None, beam: int = 4) -> list[Word]:
        """pcm: mono float32 samples at 16 kHz (bytes of float32, array('f'), or numpy array)."""
        L = _load_lib()
        buf = pcm if isinstance(pcm, (bytes, bytearray)) else memoryview(pcm).cast("B").tobytes()
        n = len(buf) // 4
        arr = (ctypes.c_float * n).from_buffer_copy(buf[: n * 4])
        out: list[Word] = []
        with self._lock:
            f = L.tinyasr_file_new(self._m, arr, n, lang.encode() if lang else None, beam)
            if not f:
                raise RuntimeError("tinyasr_file_new failed")
            try:
                while True:
                    r = L.tinyasr_file_next(f)
                    if r is None:
                        break
                    out += [Word(w["text"], float(w["start"]), float(w["end"])) for w in json.loads(r)]
            finally:
                L.tinyasr_file_free(f)
        return out

    def close(self):
        if getattr(self, "_m", None):
            _load_lib().tinyasr_free(self._m)
            self._m = None

    __del__ = close
