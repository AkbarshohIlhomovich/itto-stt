"""itto-stt: offline speech-to-text, the voice module of the ITTO AI assistant.

    >>> import itto_stt
    >>> stt = itto_stt.STT("uz")
    >>> stt.transcribe("voice.ogg").text
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import audio, uzbek
from .engine import LANGUAGES, Model, Word

__all__ = ["STT", "Result", "Segment", "Word", "LANGUAGES", "transcribe"]
__version__ = "0.1.0"


@dataclass
class Segment:
    start: float
    end: float
    text: str


@dataclass
class Result:
    text: str
    language: str
    duration: float
    words: list[Word] = field(default_factory=list)
    segments: list[Segment] = field(default_factory=list)


def _segments(words: list[Word], max_len: float = 7.0, max_chars: int = 84, gap: float = 0.8):
    groups, cur = [], []
    for w in words:
        if cur and (w.start - cur[-1].end > gap or w.end - cur[0].start > max_len
                    or sum(len(x.text) + 1 for x in cur) + len(w.text) > max_chars):
            groups.append(cur)
            cur = []
        cur.append(w)
        if w.text.endswith((".", "!", "?")) and w.end - cur[0].start > 1.5:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


class STT:
    """Speech-to-text for one language. ``lang``: a key of ``LANGUAGES`` (uz, en, ru, ...)."""

    _cache: dict[str, Model] = {}

    def __init__(self, lang: str = "uz", beam: int = 4, threads: int | None = None,
                 numbers: bool = True, raw: bool = False):
        key = lang.lower()
        if key not in LANGUAGES:
            raise ValueError(f"unknown language '{lang}', choose from: {', '.join(sorted(LANGUAGES))}")
        model_name, self.code = LANGUAGES[key]
        if model_name not in self._cache:
            self._cache[model_name] = Model(model_name, threads=threads)
        self.model = self._cache[model_name]
        self.lang, self.beam, self.numbers, self.raw = key, beam, numbers, raw

    def _post(self, text: str, whole: bool = True) -> str:
        """whole=False: a subtitle cue that may end mid-sentence (no final mark added)."""
        text = " ".join(text.split())
        if self.raw:
            return text
        if self.lang in ("uz", "uz-latn"):
            if whole:
                return uzbek.normalize(text, numbers=self.numbers)
            return uzbek.words_to_numbers(text) if self.numbers else text
        return uzbek.fix_case(text) if whole else text

    def transcribe(self, source) -> Result:
        """source: a file path (any audio ffmpeg reads) or float32 16 kHz mono PCM bytes."""
        pcm = source if isinstance(source, (bytes, bytearray)) else audio.load(source)
        words = self.model.words(pcm, self.code, self.beam)
        if not self.raw and self.lang in ("uz", "uz-latn"):
            words = [Word(uzbek.to_latin(w.text), w.start, w.end) for w in words]
        segs = [Segment(g[0].start, g[-1].end, self._post(" ".join(w.text for w in g), whole=False))
                for g in _segments(words)]
        if not self.raw:
            for i, sg in enumerate(segs):  # a cue that starts a sentence starts with a capital
                if i == 0 or segs[i - 1].text.endswith((".", "!", "?", "…")):
                    sg.text = uzbek.fix_case(sg.text)
        return Result(self._post(" ".join(w.text for w in words)), self.code, len(pcm) / 4 / audio.RATE,
                      words, segs)


def transcribe(path, lang: str = "uz", **kw) -> str:
    """One-shot helper: text of an audio file."""
    return STT(lang, **kw).transcribe(path).text
