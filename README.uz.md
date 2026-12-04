# itto-stt

[English](README.md) | **O'zbekcha**

Internetsiz ishlaydigan nutqni matnga o'girish: oddiy protsessorda, 23 tilda, 12 ta ixcham model bilan. O'zbekcha natija esa odam yozgandek chiqadi: to'g'ri lotin imlosi, bosh harflar, tinish belgilari va raqamlar.

> itto-stt — Telegram'dagi shaxsiy AI yordamchi **ITTO**ning ovoz moduli.

## Nima uchun

- **Bulut ham, GPU ham kerak emas.** 4 yadroli kompyuter bir daqiqalik ovozni taxminan 5 soniyada o'giradi. Model ~1 soniyada yuklanadi, ~50 MB xotira oladi.
- **Telegram ovozli xabarlari to'g'ridan-to'g'ri o'qiladi**: `.ogg` (Opus), `.mp3`, `.m4a`, `.wav` va ffmpeg ochadigan boshqa formatlar.
- **O'zbekcha imlo qatlami**: `ş → sh`, `ç → ch`, `ö → o'`, `ğ → g'`, `ı → i`; ruscha so'zlar lotinga o'tadi; gap boshi bosh harf, oxirida nuqta yoki so'roq.
- **Raqamlar**: «yigirma besh ming» → `25000`, «o'n beshta» → `15 ta`, «yigirma birinchi xona» → `21-xona`.
- **Subtitr**: `--srt` har bir so'zning vaqt belgisidan foydalanadi.

## O'rnatish

Kerak bo'ladi: Rust (kutubxonani yig'ish uchun) va Python 3.9 yoki yangirog'i.

```bash
git clone https://github.com/AkbarshohIlhomovich/itto-stt
cd itto-stt
./scripts/build.sh              # target/release/libtinyasr.so paydo bo'ladi
pip install -e ".[ffmpeg]"      # tizimda ffmpeg bo'lsa, [ffmpeg] shart emas
```

Modellar repo ichida (`models/`), alohida yuklab olish shart emas. Boshqa joyda saqlasangiz: `ITTO_STT_MODELS=/yo'l/models`.

## Buyruq qatori

```bash
itto-stt ovoz.ogg                    # o'zbekcha matn
itto-stt --srt ovoz.ogg > ovoz.srt   # vaqt belgilari bilan subtitr
itto-stt --json ovoz.ogg             # har bir so'z va uning vaqti
itto-stt -o natija/ *.ogg            # ko'p faylni bir yo'la: natija/*.txt
itto-stt -l ru suhbat.m4a            # ruscha
itto-stt -l en dars.mp3              # inglizcha
itto-stt --no-numbers ovoz.ogg       # raqamlarni so'z holida qoldirish
itto-stt --raw ovoz.ogg              # modelning xom chiqishi
```

Haqiqiy ovozli xabardan namuna:

```text
$ itto-stt --srt ovoz.ogg
3
00:00:09,360 --> 00:00:13,640
Tekshirib chiq, odamlar nima qilyapti, kiryaptimi, kirgandan keyin nima ish
```

## Python'dan

```python
from itto_stt import STT

stt = STT("uz")
natija = stt.transcribe("ovoz.ogg")

print(natija.text)                    # to'liq matn
print(natija.duration)                # audio uzunligi, soniya
for s in natija.segments:
    print(s.start, s.end, s.text)     # subtitr bo'laklari
```

Imlo qatlamini boshqa matnga ham qo'llash mumkin:

```python
from itto_stt import uzbek

uzbek.normalize("narxi yigirma besh ming so'm boldimi")  # "Narxi 25000 so'm boldimi?"
```

«Bir kun», «ming rahmat», «bitta non» kabi gaplar o'zgarmaydi: bu yerda so'z raqam ma'nosida emas.

## O'zbekcha natijalar

37 ta haqiqiy Telegram ovozli xabari (297 soniya nutq, 33 tasi qo'lda yozilgan matn bilan), 4 oqim, Intel Broadwell.
Oldin ishlatgan modelimiz GigaAM bilan solishtirildi.

| Tizim | WER (xato) | Butun to'plam uchun vaqt |
|---|---|---|
| **itto-stt**, `uz`, beam 4 | **17.7 %** | **24 s** |
| itto-stt, `uz-latn`, beam 4 | 19.3 % | |
| itto-stt, `uz`, greedy | 22.2 % | |
| GigaAM (server) | 20.9 % | 124 s |

Natija: aniqroq va **~5 barobar tez**. Imlo qatlamining hissasi: o'sha 33 ta ovozda modelning xom chiqishi
(`ş`, `ç`, `ö` bilan) 46.8 % xato beradi, shu paket orqali (raqamlarsiz) — 18.0 %.

## Tillar

O'zbek (lotin, kirill), ingliz, rus, ukrain, ispan, italyan, portugal, fransuz, nemis, polyak, chex, slovak,
turk, ozarbayjon, arab, fors, kxmer, hind, marathi, urdu, indonez, malay, xitoy — jami 23 til.

| `--lang` | Model |
|---|---|
| `uz`, `uz-latn`, `uz-cyrl` | `uz` |
| `en`, `ru`, `uk` | `en-ru-uk` |
| `es`, `it`, `pt` | `en-es-it-pt` |
| `fr`, `de` | `fr-de` |
| `pl`, `cs`, `sk` | `pl-cs-sk` |
| `tr`, `az` | `tr-az` |
| `ar` | `ar` |
| `fa` | `en-fa` |
| `km` | `en-km` |
| `hi`, `mr`, `ur` | `hi-mr-ur` |
| `id`, `ms` | `id-ms` |
| `zh`, `zh-hant` | `zh` |

## Sinovlar

```bash
pip install -e ".[test]"
pytest
```

## Litsenziya

GPL-3.0-or-later ([LICENSE](LICENSE)), kod ham, modellar ham. Shu kutubxona yoki modellar bilan dastur
tarqatsangiz, uning manba kodini ham ochiq qiling.

Based on [tinyasr](https://github.com/dkaraush/tinyasr) by dkaraush (GPL-3.0), modified.

- Modellar asosan [YODAS v3](https://huggingface.co/datasets/espnet/yodas3) (ESPnet,
  [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)) to'plamida o'qitilgan; manbalar ro'yxati to'plam sahifasida.
- O'zbekcha model [kotib.ai](https://kotib.ai/) bilan hamkorlikda o'qitilgan: ular ma'lumot yig'ish va baholashga hissa qo'shgan.
- Nutqni aniqlash (VAD): [Silero VAD](https://github.com/snakers4/silero-vad) (MIT).
