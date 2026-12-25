"""Urdu desktop-publishing text tools, in the spirit of InPage.

Independent implementations on plain Unicode text; no InPage code, fonts or
file formats are involved.
"""
from __future__ import annotations
import re

from .urdu import URDU_TOKEN

KASHIDA = "\u0640"
URDU_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
_TO_URDU = str.maketrans("0123456789٠١٢٣٤٥٦٧٨٩", URDU_DIGITS * 2)
_TO_ENGLISH = str.maketrans(URDU_DIGITS + "٠١٢٣٤٥٦٧٨٩", "0123456789" * 2)
_PUNCTUATION = str.maketrans({",": "،", ";": "؛", "?": "؟"})
_LETTERS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ", "ۀ": "ۂ"})
_URDU = r"\u0600-\u06ff"

AERAB = (
    ("َ", "Zabar"), ("ِ", "Zer"), ("ُ", "Pesh"), ("ّ", "Tashdeed"), ("ْ", "Jazm"),
    ("ً", "Do zabar"), ("ٍ", "Do zer"), ("ٌ", "Do pesh"), ("ٰ", "Khari zabar"),
    ("ٖ", "Khari zer"), ("ٗ", "Ulta pesh"), ("ٔ", "Hamza above"), ("ٓ", "Madda"),
)
SYMBOLS = (
    ("ﷺ", "Durood"), ("ؐ", "Durood sign"), ("ؑ", "Alaihis salam"), ("ؓ", "Razi Allahu anhu"),
    ("ؒ", "Rahmatullah alaih"), ("ؔ", "Takhallus (pen name)"), ("﷽", "Bismillah"),
    ("ﷲ", "Allah"), ("۝", "End of ayah"), ("۞", "Rub el hizb"), ("﴿", "Ayah bracket, opening"),
    ("﴾", "Ayah bracket, closing"), ("؎", "Shair sign"), ("؏", "Misra sign"), ("؁", "Year sign (sanah)"),
    ("؀", "Number sign"), ("۔", "Khatma"), ("،", "Urdu comma"), ("؛", "Urdu semicolon"),
    ("؟", "Urdu question mark"), ("٪", "Per cent"), ("“", "Quote, opening"), ("”", "Quote, closing"),
)
_MARKS = re.compile("[\u064b-\u065f\u0670\u0610-\u061a]")
# Letters that never join to the letter after them cannot be stretched.
_NON_JOINING = set("اآأإدڈذرڑزژوؤےۓءۃ")
_STRETCH_AFTER = "سشصضطظعغفقکگلمنہھیبپتٹثجچحخئ"


def urdu_digits(text):
    return text.translate(_TO_URDU)


def english_digits(text):
    return text.translate(_TO_ENGLISH)


def remove_aerab(text):
    return _MARKS.sub("", text)


def remove_kashida(text):
    return text.replace(KASHIDA, "")


def add_kashida(text, length=1):
    """Stretch each Urdu word once, at its last join that can carry it."""
    def stretch(match):
        word = match.group()
        if len(remove_aerab(word)) < 3:
            return word
        for i in range(len(word) - 2, -1, -1):
            j = i + 1
            while j < len(word) and _MARKS.match(word[j]):
                j += 1
            # Keep lam-alef together: it is a single shape.
            if j < len(word) and word[i] in _STRETCH_AFTER and word[j] not in "ءھ" and not (word[i] == "ل" and word[j] in "اآأإ"):
                return word[:j] + KASHIDA * length + word[j:]
        return word
    # Tokens already holding a kashida grow at the same place.
    if KASHIDA in text:
        return re.sub(KASHIDA + "+", lambda m: m.group() + KASHIDA * length, text)
    return URDU_TOKEN.sub(stretch, text)


def clean_urdu(text):
    """Repair text pasted from Arabic keyboards, PDFs and old converters."""
    text = text.translate(_LETTERS)
    text = re.sub(rf"(?<=[{_URDU}])(\s*)([,;?])", lambda m: m.group(2).translate(_PUNCTUATION), text)
    text = re.sub(rf"(?<=[\u0621-\u06d3])\s*\.(?=\s|$)", "۔", text)
    text = re.sub(r"[ \t]+([۔،؛؟!])", r"\1", text)
    text = re.sub(rf"([،؛؟])(?=[\u0621-\u06d3])", r"\1 ", text)
    return re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", text)


def couplets(text):
    """Split text into verse pairs of misras for poetry layouts."""
    lines = [line.strip() for line in re.split(r"[\n\u2028\u2029]+", text) if line.strip()]
    return [(lines[i], lines[i + 1] if i + 1 < len(lines) else "") for i in range(0, len(lines), 2)]
