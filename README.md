# itto-stt

**English** | [O'zbekcha](README.uz.md)

Offline speech-to-text that runs on a plain CPU: 23 languages, 12 compact models, and a post-processing layer that makes Uzbek output read like it was typed by a person.

> itto-stt is the voice module of **ITTO**, a personal AI assistant on Telegram.

```text
$ itto-stt voice.ogg
Keyin yana bitta narsa, masalan, hujjatchida 20 bet so'raydigan bo'lsak, 25 bet, 22 bet,
shunga o'xshash ko'proq qilib yasab berishimiz kerak-da ularga.
```

## Highlights

- **No cloud, no GPU.** A 4-core laptop transcribes a minute of speech in about 5 seconds; a model loads in ~1 s and needs ~50 MB of RAM.
- **Telegram voice messages work out of the box**: `.ogg`/Opus, `.mp3`, `.m4a`, `.wav`, anything ffmpeg reads.
- **Uzbek done properly**: official Latin alphabet (`sh`, `ch`, `o'`, `g'`), Russian loanwords transliterated, capitals and sentence-final punctuation, spoken numbers turned into digits.
- **Subtitles**: `--srt` uses word-level timestamps from the decoder; `--json` gives every word with its start and end.
- **Python API and CLI** in one small package with no required dependencies.

## Install

You need Rust (for the native library) and Python 3.9+.

```bash
git clone https://github.com/AkbarshohIlhomovich/itto-stt
cd itto-stt
./scripts/build.sh                  # -> target/release/libtinyasr.so
pip install -e ".[ffmpeg]"          # [ffmpeg] pulls a static ffmpeg; skip it if ffmpeg is already installed
```

The models (`models/*.tzf.gz`) ship inside the repository, so there is nothing else to download.
If they live somewhere else, point `ITTO_STT_MODELS` at that folder; `ITTO_STT_LIB` overrides the library path.

## Command line

```bash
itto-stt voice.ogg                       # Uzbek (default), plain text
itto-stt -l en lecture.mp3               # English
itto-stt -l ru --srt call.m4a > call.srt # Russian subtitles
itto-stt --json voice.ogg                # words + timestamps
itto-stt -o out/ *.ogg                   # a folder of voice notes -> out/*.txt
itto-stt --beam 1 -v voice.ogg           # greedy decoding (faster) + timing on stderr
```

| Option | Meaning |
|---|---|
| `-l, --lang` | language code from the table below (default `uz`) |
| `--srt` / `--json` | subtitle or JSON output instead of plain text |
| `-o, --output` | file (one input) or directory (many inputs) |
| `--beam N` | beam width, `1` = greedy; default `4` |
| `--threads N` | CPU threads (default: up to 4) |
| `--no-numbers` | keep Uzbek numbers spelled out |
| `--raw` | print the model output untouched |

Sample `--srt` output for a Russian clip:

```text
2
00:00:02,080 --> 00:00:04,160
Завтра у нас встреча в 10 утра.
```

## Python

```python
import itto_stt

stt = itto_stt.STT("uz")               # the model is loaded once and cached
result = stt.transcribe("voice.ogg")

print(result.text)
for seg in result.segments:            # subtitle-sized chunks
    print(f"{seg.start:6.2f} {seg.end:6.2f}  {seg.text}")
for w in result.words[:5]:             # every word with timestamps
    print(w.text, w.start, w.end)

# one-liner
itto_stt.transcribe("meeting.mp3", lang="en")
```

`transcribe()` also accepts raw audio: 16 kHz mono float32 PCM as `bytes`.

The Uzbek layer can be used on any text, e.g. the output of another recognizer:

```python
from itto_stt import uzbek

uzbek.normalize("narxi yigirma besh ming so'm boldimi")   # "Narxi 25000 so'm boldimi?"
uzbek.to_latin("öylaşni boşlayapsan")                     # "o'ylashni boshlayapsan"
uzbek.words_to_numbers("o'n beshta kitob")                # "15 ta kitob"
```

## What the Uzbek layer does

| Model says | itto-stt prints |
|---|---|
| `eşityapsan`, `qaçon`, `öylaş`, `ğalaba` | `eshityapsan`, `qachon`, `o'ylash`, `g'alaba` |
| `bu сразу boşlayapsan` | `bu srazu boshlayapsan` |
| `yigirma besh ming so'm` | `25000 so'm` |
| `o'n beshta`, `yigirma birinchi xona` | `15 ta`, `21-xona` |
| `bir kun`, `ming rahmat` | unchanged: not numbers in context |
| `eşityapsanmi` | `Eshityapsanmi?` |

## Uzbek benchmark

37 real Telegram voice messages (297 s of speech; 33 with human transcripts), Intel Broadwell, 4 threads.
Compared with GigaAM, the Uzbek model we used before.

| System | WER | Time for the whole set |
|---|---|---|
| **itto-stt**, `uz`, beam 4 | **17.7 %** | **24 s** |
| itto-stt, `uz-latn`, beam 4 | 19.3 % | |
| itto-stt, `uz`, greedy | 22.2 % | |
| GigaAM (server) | 20.9 % | 124 s |

About **5× faster** and more accurate. The Latin layer is what makes the numbers comparable: on the same
33 clips the raw model output (with `ş`, `ç`, `ö`) scores 46.8 % WER against human Latin transcripts, the same
audio through this package (numbers off) 18.0 %.

## Languages

| Language | `--lang` | Model |
|---|---|---|
| Uzbek (Latin, Russian words transliterated) | `uz` | `uz` |
| Uzbek (Latin) / (Cyrillic) | `uz-latn` / `uz-cyrl` | `uz` |
| English | `en` | `en-ru-uk` |
| Russian, Ukrainian | `ru`, `uk` | `en-ru-uk` |
| Spanish, Italian, Portuguese | `es`, `it`, `pt` | `en-es-it-pt` |
| French, German | `fr`, `de` | `fr-de` |
| Polish, Czech, Slovak | `pl`, `cs`, `sk` | `pl-cs-sk` |
| Turkish, Azerbaijani | `tr`, `az` | `tr-az` |
| Arabic | `ar` | `ar` |
| Persian | `fa` | `en-fa` |
| Khmer | `km` | `en-km` |
| Hindi, Marathi, Urdu | `hi`, `mr`, `ur` | `hi-mr-ur` |
| Indonesian, Malay | `id`, `ms` | `id-ms` |
| Chinese (Simplified / Traditional) | `zh` / `zh-hant` | `zh` |

Each model is 30–37 MB gzipped and is loaded only when its language is requested.

## Repository layout

```text
src/, include/     native recognizer (Rust, C API in include/tinyasr.h)
models/            recognition models + Silero VAD
itto_stt/          Python package: engine (ctypes), audio, uzbek, cli
scripts/build.sh   builds target/release/libtinyasr.so
tests/             pytest suite
```

Run the tests with `pip install -e ".[test]" && pytest`.

## Building notes

`scripts/build.sh` runs `cargo rustc --release --features c-api --crate-type cdylib`. The library has no
dependencies of its own and picks SIMD kernels (AVX-512 VNNI, AVX-VNNI, AVX2, AVX, NEON) at runtime.
A recent stable Rust (edition 2024) and a C linker are required; without a system `cc`, any linker works,
for example `zig cc` via `CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_LINKER`.

## License and credits

GPL-3.0-or-later, see [LICENSE](LICENSE). This covers the code and the model files: if you ship an app with
them, publish its source code too.

Based on [tinyasr](https://github.com/dkaraush/tinyasr) by dkaraush (GPL-3.0), modified.

- The models were trained mainly on [YODAS v3](https://huggingface.co/datasets/espnet/yodas3) (ESPnet,
  [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)), Creative Commons YouTube audio; per-source
  attribution is on the dataset card.
- The Uzbek model was trained in collaboration with [kotib.ai](https://kotib.ai/), which contributed to dataset
  collection and benchmarking.
- Voice activity detection: [Silero VAD](https://github.com/snakers4/silero-vad) (MIT).
