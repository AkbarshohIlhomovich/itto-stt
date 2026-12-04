"""Uzbek post-processing for itto-stt.

The Uzbek model writes Latin Uzbek with Turkish-style letters (ş, ç, ö, ğ, ı) and, in the
``uz-Latin-Russian`` mode, keeps Russian loanwords in Cyrillic. This module turns that into the
official Uzbek Latin alphabet (sh, ch, o', g'), fixes sentence capitals and final punctuation,
and can turn spelled-out numbers into digits ("yigirma besh ming" -> "25000").
"""
from __future__ import annotations

import re

__all__ = ["to_latin", "fix_case", "fix_punct", "words_to_numbers", "normalize"]

_LETTERS = {
    "ş": "sh", "Ş": "Sh", "ç": "ch", "Ç": "Ch", "ö": "o'", "Ö": "O'", "ğ": "g'", "Ğ": "G'",
    "ü": "u", "Ü": "U", "ı": "i", "İ": "I", "ñ": "ng", "Ñ": "Ng",
    "ʻ": "'", "ʼ": "'", "’": "'", "‘": "'", "`": "'", "´": "'",
}
_CYR = dict(zip("абвгдезийклмнопрстуфхыэ", "abvgdeziyklmnoprstufxie"))
_CYR.update({"ё": "yo", "ж": "j", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ь": "",
             "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h"})
_CYR.update({k.upper(): v.capitalize() for k, v in list(_CYR.items())})
_TABLE = str.maketrans({**_LETTERS, **_CYR})


def to_latin(text: str) -> str:
    """ş/ç/ö/ğ/ı and Cyrillic letters -> official Uzbek Latin; collapses whitespace."""
    return re.sub(r"\s+", " ", text.translate(_TABLE)).strip()


def fix_case(text: str) -> str:
    """Capital letter at the start of the text and after . ! ?"""
    return re.sub(r"(^|[.!?…]\s+)([^\W\d_])", lambda m: m.group(1) + m.group(2).upper(), text)


_QUESTION = re.compile(r"(mi|mikan|ми)$|^(nima|qanday|qachon|qayer\w*|nega|nechta|qaysi|kim|necha)\b", re.I)


def fix_punct(text: str) -> str:
    """Ends every text with . or ? (a sentence with a question particle gets ?), removes space before marks."""
    text = re.sub(r"\s+([,.!?;:])", r"\1", text).strip()
    if not text or text[-1] in ".!?…":
        return text
    last = re.split(r"[.!?]\s+", text)[-1]
    words = re.findall(r"[\w']+", last.lower())
    q = bool(words) and (_QUESTION.search(words[-1]) is not None or _QUESTION.search(words[0]) is not None)
    return text + ("?" if q else ".")


# ---- numbers ---------------------------------------------------------------------------
_UNITS = {"nol": 0, "bir": 1, "ikki": 2, "uch": 3, "to'rt": 4, "besh": 5, "olti": 6, "yetti": 7,
          "sakkiz": 8, "to'qqiz": 9}
_TENS = {"o'n": 10, "yigirma": 20, "o'ttiz": 30, "qirq": 40, "ellik": 50, "oltmish": 60,
         "yetmish": 70, "sakson": 80, "to'qson": 90}
_SCALES = {"ming": 1000, "million": 10**6, "milliard": 10**9, "trillion": 10**12}
_NUMWORDS = {**_UNITS, **_TENS, "yuz": 100, **_SCALES}
# forms that glue a suffix to the last number word: beshta, ikkita, beshinchi, o'ninchi, yuzta
_ALIASES = {"bitta": ("bir", "ta"), "ikkita": ("ikki", "ta"), "oltita": ("olti", "ta"),
            "yettita": ("yetti", "ta"), "birinchi": ("bir", "-"), "ikkinchi": ("ikki", "-"),
            "oltinchi": ("olti", "-"), "yettinchi": ("yetti", "-")}
_SUFFIXES = (("inchi", "-"), ("nchi", "-"), ("ta", " ta"))


def _split_word(w: str):
    """'beshta' -> ('besh', ' ta'); 'yigirma' -> ('yigirma', ''); 'salom' -> None"""
    lw = w.lower()
    if lw in _NUMWORDS:
        return lw, ""
    if lw in _ALIASES:
        base, suf = _ALIASES[lw]
        return base, " ta" if suf == "ta" else suf
    for suf, out in _SUFFIXES:
        if lw.endswith(suf) and lw[: -len(suf)] in _NUMWORDS:
            return lw[: -len(suf)], out
    return None


def _value(words: list[str]) -> int | None:
    total, group, seen = 0, 0, False
    last_scale = 10**18
    for w in words:
        v = _NUMWORDS[w]
        if w in _UNITS or w in _TENS:
            group += v
        elif w == "yuz":
            group = (group or 1) * 100
        else:  # ming / million / milliard
            if v >= last_scale:
                return None
            total += (group or 1) * v
            group, last_scale = 0, v
        seen = True
    return total + group if seen else None


_TOKEN = re.compile(r"([\w']+)|(\W+)", re.UNICODE)
_LONE_KEEP = {"yuz", "ming", "million", "milliard", "trillion", "bir", "ikki", "uch", "to'rt", "besh",
              "olti", "yetti", "sakkiz", "to'qqiz", "nol"}


def words_to_numbers(text: str) -> str:
    """Spelled-out Uzbek numbers -> digits.

    "yigirma besh ming" -> "25000", "o'n beshta" -> "15 ta", "yigirma birinchi" -> "21-".
    A lone small word ("bir kun", "ming rahmat", "uch") is left alone: it is usually not a number.
    """
    parts = [m.group(0) for m in _TOKEN.finditer(text)]
    out, i = [], 0
    while i < len(parts):
        run, j, suffix = [], i, ""
        while j < len(parts):
            tok = parts[j]
            sp = _split_word(tok) if re.match(r"[\w']", tok) else None
            if sp is None:
                break
            run.append((j, sp[0], tok))
            if sp[1]:
                suffix = sp[1]
                j += 1
                break
            # next token must be plain whitespace to keep the run going
            if j + 1 < len(parts) and parts[j + 1] == " ":
                j += 2
            else:
                j += 1
                break
        if run:
            words = [w for _, w, _ in run]
            val = _value(words)
            lone_plain = len(words) == 1 and words[0] in _LONE_KEEP and suffix != "-"
            lone_small = len(words) == 1 and val is not None and val < 10 and suffix == " ta"
            if val is None or lone_plain or lone_small:
                out.append(parts[i])
                i += 1
                continue
            end = run[-1][0]
            if suffix == "-" and not (end + 2 < len(parts) and parts[end + 1] == " "
                                      and re.match(r"[^\W\d_]", parts[end + 2])):
                out.append("".join(parts[i:end + 1]))  # "beshinchi." with no noun after: keep the word
                i = end + 1
                continue
            out.append(f"{val}{suffix}")
            i = end + 1
            if suffix == "-" and i < len(parts) and parts[i] == " ":
                i += 1  # ordinal sticks to its noun: "21-xona"
            continue
        out.append(parts[i])
        i += 1
    return "".join(out)


def normalize(text: str, numbers: bool = True) -> str:
    """Full Uzbek layer: Latin letters, numbers (optional), capitals, final punctuation."""
    t = to_latin(text)
    if numbers:
        t = words_to_numbers(t)
    return fix_punct(fix_case(t))
