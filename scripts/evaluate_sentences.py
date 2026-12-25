#!/usr/bin/env python3
"""Measure whole-sentence Roman Urdu conversion on everyday sentences.

tests/data/roman_sentences.tsv holds hand-written Roman/Urdu pairs. They were
used while improving the converter, so this is a regression check rather than
an independent accuracy claim. Pass another TSV file to test new sentences.
"""
from difflib import SequenceMatcher
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nexapage.urdu import language, normalise_urdu


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tests/data/roman_sentences.tsv"
    engine = language()
    for full, label in ((False, "Reviewed words only"), (True, "Every word")):
        right = total = sentences = count = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            roman, urdu = line.split("\t")
            got = normalise_urdu(engine.convert_text(roman, full=full)).split()
            want = normalise_urdu(urdu).split()
            right += sum(m.size for m in SequenceMatcher(None, got, want, False).get_matching_blocks())
            total += len(want)
            count += 1
            sentences += got == want
            if full and got != want:
                print(roman, "->", " ".join(got))
        print(f"{label}: {right}/{total} words ({right / total:.1%}), {sentences}/{count} whole sentences")


if __name__ == "__main__":
    main()
