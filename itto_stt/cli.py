"""itto-stt command line: itto-stt voice.ogg [--lang uz] [--srt | --json]"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import LANGUAGES, STT, __version__


def _ts(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def to_srt(segments) -> str:
    return "\n".join(f"{i}\n{_ts(s.start)} --> {_ts(s.end)}\n{s.text}\n" for i, s in enumerate(segments, 1))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="itto-stt", description="Offline speech-to-text (ITTO voice module).")
    ap.add_argument("files", nargs="+", type=Path, help="audio files: .ogg (Telegram voice), .wav, .mp3, .m4a ...")
    ap.add_argument("-l", "--lang", default="uz", help=f"language (default uz): {', '.join(sorted(LANGUAGES))}")
    fmt = ap.add_mutually_exclusive_group()
    fmt.add_argument("--srt", action="store_true", help="SubRip subtitles with timestamps")
    fmt.add_argument("--json", action="store_true", help="JSON with words and segments")
    ap.add_argument("-o", "--output", type=Path, help="write to this file (one input) or directory")
    ap.add_argument("--beam", type=int, default=4, help="beam width, 1 = greedy (faster)")
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--no-numbers", action="store_true", help="keep Uzbek numbers as words")
    ap.add_argument("--raw", action="store_true", help="model output as is, no post-processing")
    ap.add_argument("-v", "--verbose", action="store_true", help="timing to stderr")
    ap.add_argument("--version", action="version", version=f"itto-stt {__version__}")
    a = ap.parse_args(argv)

    try:
        t0 = time.time()
        stt = STT(a.lang, beam=a.beam, threads=a.threads, numbers=not a.no_numbers, raw=a.raw)
        if a.verbose:
            print(f"model {stt.model.name} [{stt.code}] loaded in {time.time() - t0:.2f}s", file=sys.stderr)
    except (ValueError, FileNotFoundError, RuntimeError, OSError) as e:
        print(f"itto-stt: {e}", file=sys.stderr)
        return 2
    rc = 0
    for f in a.files:
        try:
            t0 = time.time()
            r = stt.transcribe(f)
        except (FileNotFoundError, RuntimeError) as e:
            print(f"itto-stt: {f}: {e}", file=sys.stderr)
            rc = 1
            continue
        if a.verbose:
            print(f"{f.name}: {r.duration:.1f}s audio in {time.time() - t0:.2f}s", file=sys.stderr)
        if a.srt:
            out, ext = to_srt(r.segments), ".srt"
        elif a.json:
            out = json.dumps({"file": str(f), "language": r.language, "duration": round(r.duration, 2),
                              "text": r.text,
                              "segments": [vars(s) for s in r.segments],
                              "words": [vars(w) for w in r.words]}, ensure_ascii=False, indent=1)
            ext = ".json"
        else:
            out, ext = r.text, ".txt"
        if a.output:
            dest = a.output / (f.stem + ext) if (a.output.is_dir() or len(a.files) > 1) else a.output
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(out + "\n", encoding="utf-8")
        else:
            if len(a.files) > 1 and not (a.srt or a.json):
                print(f"# {f.name}")
            print(out)
    return rc


if __name__ == "__main__":
    sys.exit(main())
