"""Offline statistical Roman Urdu reader.

A noisy-channel model: letter statistics learned by scripts/train_translit.py
say how each Urdu letter tends to be written in Roman, and word frequency says
which Urdu words are likely. Known words come from a letter tree; names and
other new words are spelled out letter by letter.
"""
from __future__ import annotations
from collections import defaultdict
import gzip
import math
from pathlib import Path

MAX_CHUNK = 4      # Roman letters one Urdu letter may stand for
BACKOFF = 8.0      # Strength of the letter's overall statistics
FLOOR = -13.0      # Log probability of an unseen letter/spelling pair
BEAM = 90
LETTER_WEIGHT = 0.8


class Transliterator:
    def __init__(self, path: Path, vocabulary: dict[str, float]):
        """vocabulary maps normalised Urdu words to a log prior."""
        counts = defaultdict(dict)
        overall = defaultdict(lambda: defaultdict(float))
        with gzip.open(path, "rt", encoding="utf-8") as source:
            for line in source:
                char, follow, chunk, value = line.rstrip("\n").split("\t")
                counts[char, follow][chunk] = float(value)
                overall[char][chunk] += float(value)
        self.backoff = {}
        for char, chunks in overall.items():
            total = sum(chunks.values())
            self.backoff[char] = {k: v / total for k, v in chunks.items()}
        self.channel = {}
        for (char, follow), chunks in counts.items():
            total = sum(chunks.values()) + BACKOFF
            base = self.backoff[char]
            self.channel[char, follow] = {
                k: math.log((chunks.get(k, 0.0) + BACKOFF * p) / total) for k, p in base.items()}
        self.backoff = {c: {k: math.log(p) for k, p in v.items()} for c, v in self.backoff.items()}
        self.prior = vocabulary
        self.root: dict = {}
        bigrams = defaultdict(lambda: defaultdict(float))
        for word in vocabulary:
            node = self.root
            for char in word:
                node = node.setdefault(char, {})
            node["$"] = word
            for a, b in zip("^" + word, word + "$"):
                bigrams[a][b] += 1
        self.letters = {a: {b: math.log(v / sum(row.values())) for b, v in row.items()}
                        for a, row in bigrams.items()}

    def emissions(self, char, follow):
        return self.channel.get((char, follow)) or self.backoff.get(char) or {}

    def score(self, roman: str, urdu: str) -> float:
        """Log probability that this Urdu word would be written this way."""
        n = len(roman)
        row = {0: 0.0}
        for j, char in enumerate(urdu):
            table = self.emissions(char, urdu[j + 1] if j + 1 < len(urdu) else "$")
            following = {}
            for i, value in row.items():
                for k in range(min(MAX_CHUNK, n - i) + 1):
                    p = table.get(roman[i:i + k])
                    if p is not None and value + p > following.get(i + k, -1e9):
                        following[i + k] = value + p
            row = following
        return row.get(n, FLOOR * 2)

    def words(self, roman: str, limit=8) -> list[tuple[float, str]]:
        """Best known Urdu words, as (channel score + prior, word)."""
        n = len(roman)
        # Each state is a letter-tree node whose own letter is still to be read.
        layers = [dict() for _ in range(n + 1)]
        for char, node in self.root.items():
            layers[0][id(node)] = (0.0, char, node)
        found = {}
        for i in range(n + 1):
            pending = layers[i]
            while pending:
                silent = {}
                states = sorted(pending.values(), key=lambda s: -s[0])[:BEAM]
                for value, char, node in states:
                    for follow, child in node.items():
                        table = self.emissions(char, follow)
                        for k in range(min(MAX_CHUNK, n - i) + 1):
                            p = table.get(roman[i:i + k])
                            if p is None:
                                continue
                            score = value + p
                            if follow == "$":
                                if i + k == n:
                                    score += self.prior[child]
                                    if score > found.get(child, -1e9):
                                        found[child] = score
                                continue
                            layer = layers[i + k] if k else silent
                            key = id(child)
                            if key not in layer or score > layer[key][0]:
                                layer[key] = (score, follow, child)
                pending = silent
        return sorted(((v, w) for w, v in found.items()), reverse=True)[:limit]

    def spell(self, roman: str) -> str:
        """Letter-by-letter reading for names and words not in the vocabulary."""
        n = len(roman)
        layers = [dict() for _ in range(n + 1)]
        for char, p in self.letters["^"].items():
            layers[0][char] = LETTER_WEIGHT * p
        best = (-1e9, "")
        for i in range(n + 1):
            pending = layers[i]
            # Bound silent letters: a written letter is rarely unpronounced.
            for _ in range(2):
                silent = {}
                for text, value in sorted(pending.items(), key=lambda s: -s[1])[:BEAM]:
                    for follow, p in self.letters.get(text[-1], {}).items():
                        table = self.emissions(text[-1], follow)
                        for k in range(min(MAX_CHUNK, n - i) + 1):
                            q = table.get(roman[i:i + k])
                            if q is None:
                                continue
                            score = value + q + LETTER_WEIGHT * p
                            if follow == "$":
                                if i + k == n and score > best[0]:
                                    best = (score, text)
                                continue
                            layer = layers[i + k] if k else silent
                            if score > layer.get(text + follow, -1e9):
                                layer[text + follow] = score
                pending = silent
        return best[1]
