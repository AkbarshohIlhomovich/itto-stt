import pytest

from itto_stt import uzbek
from itto_stt.cli import _ts


@pytest.mark.parametrize("src,out", [
    ("eşityapsan", "eshityapsan"),
    ("qaçon", "qachon"),
    ("öylaşni boşlayapsan", "o'ylashni boshlayapsan"),
    ("ğalaba", "g'alaba"),
    ("ılım", "ilim"),
    ("bu сразу", "bu srazu"),
    ("oʻzbek  tili", "o'zbek tili"),
])
def test_to_latin(src, out):
    assert uzbek.to_latin(src) == out


@pytest.mark.parametrize("src,out", [
    ("yigirma besh ming", "25000"),
    ("ikki yuz ellik ming so'm", "250000 so'm"),
    ("uch million besh yuz ming", "3500000"),
    ("ikki ming yigirma besh", "2025"),
    ("o'n beshta kitob", "15 ta kitob"),
    ("yigirma birinchi xona", "21-xona"),
    ("ikki ming yigirma beshinchi yil", "2025-yil"),
    ("yuz yigirma uch, keyin qirq", "123, keyin 40"),
    # not numbers in context: left alone
    ("bir kun", "bir kun"),
    ("ming rahmat", "ming rahmat"),
    ("bitta non", "bitta non"),
    ("beshinchi", "beshinchi"),
    ("salom dunyo", "salom dunyo"),
])
def test_numbers(src, out):
    assert uzbek.words_to_numbers(src) == out


@pytest.mark.parametrize("src,out", [
    ("hozir keldim", "Hozir keldim."),
    ("eşityapsanmi", "Eshityapsanmi?"),
    ("qaçon kelasan", "Qachon kelasan?"),
    ("salom. qalaysan", "Salom. Qalaysan."),
    ("tayyor !", "Tayyor!"),
])
def test_normalize(src, out):
    assert uzbek.normalize(src) == out


def test_srt_time():
    assert _ts(3725.5) == "01:02:05,500"
