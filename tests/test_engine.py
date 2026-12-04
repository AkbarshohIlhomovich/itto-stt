"""Runs only where the library is built (scripts/build.sh)."""
import array
import math

import pytest

import itto_stt
from itto_stt import engine

try:
    engine.library_path()
    HAVE_LIB = True
except FileNotFoundError:
    HAVE_LIB = False


@pytest.mark.skipif(not HAVE_LIB, reason="libtinyasr not built")
def test_model_loads_and_silence_is_empty():
    stt = itto_stt.STT("uz")
    assert "uz-Latin-Russian" in stt.model.languages
    pcm = array.array("f", (0.001 * math.sin(i / 7) for i in range(16000 * 2))).tobytes()
    r = stt.transcribe(pcm)
    assert r.text == "" and r.segments == []
    assert abs(r.duration - 2.0) < 1e-6


def test_unknown_language():
    with pytest.raises(ValueError):
        itto_stt.STT("xx")
