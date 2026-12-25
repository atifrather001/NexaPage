#!/usr/bin/env python3
"""Learn how Urdu letters are written in Roman Urdu, from the bundled lexicons.

Every Urdu letter is modelled as emitting zero to four Roman letters (its sound
plus any unwritten short vowel), conditioned on the letter that follows it.
Expectation-maximisation aligns the pairs, so no hand-written rules are needed.
Only aggregate letter statistics are written; no network access is used.
"""
from collections import defaultdict
import gzip
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nexapage.urdu import ASSETS, curated_vocabulary, normalise_urdu
from nexapage.translit import BACKOFF, MAX_CHUNK

ITERATIONS = 6
MIN_COUNT = 1.5


def training_pairs():
    pairs = {}
    for path in sorted((ASSETS / "aksharantar").glob("*.tsv.gz")):
        weight = 1.0 if path.name.startswith("dakshina-") else 0.5
        with gzip.open(path, "rt", encoding="utf-8") as source:
            for line in source:
                roman, urdu, _ = line.rstrip("\n").split("\t")
                pairs[roman, normalise_urdu(urdu)] = weight
    for roman, values in curated_vocabulary()[0].items():
        urdu = normalise_urdu(values[0])
        if " " not in urdu:
            pairs[roman, urdu] = 1.0
    return [(r, u, w) for (r, u), w in sorted(pairs.items())
            if u and re.fullmatch("[a-z]{2,30}", r) and len(r) <= 4 * len(u)]


def main():
    pairs = training_pairs()
    prob = {}
    for iteration in range(ITERATIONS):
        counts = defaultdict(float)
        likelihood = used = 0
        for roman, urdu, weight in pairs:
            n, m = len(roman), len(urdu)
            arcs = []
            for j, char in enumerate(urdu):
                follow = urdu[j + 1] if j + 1 < m else "$"
                row = []
                for i in range(n + 1):
                    for k in range(min(MAX_CHUNK, n - i) + 1):
                        chunk = roman[i:i + k]
                        if iteration:
                            p = prob.get((char, follow, chunk), 0.0)
                        else:
                            # Mildly prefer one or two letters per Urdu letter.
                            p = (0.15, 1.0, 0.7, 0.1, 0.02)[k]
                        if p:
                            row.append((i, i + k, chunk, p))
                arcs.append((char, follow, row))
            forward = [[0.0] * (n + 1) for _ in range(m + 1)]
            forward[0][0] = 1.0
            for j, (_, _, row) in enumerate(arcs):
                for a, b, _, p in row:
                    forward[j + 1][b] += forward[j][a] * p
            total = forward[m][n]
            if total <= 0:
                continue
            backward = [0.0] * n + [1.0]
            for j in range(m - 1, -1, -1):
                char, follow, row = arcs[j]
                previous = [0.0] * (n + 1)
                for a, b, chunk, p in row:
                    tail = backward[b] * p
                    if tail:
                        previous[a] += tail
                        if forward[j][a]:
                            counts[char, follow, chunk] += weight * forward[j][a] * tail / total
                backward = previous
            likelihood += math.log(total)
            used += 1
        prob = estimate(counts)
        print(f"iteration {iteration + 1}: {used} pairs, mean log likelihood {likelihood / used:.3f}")
    target = ASSETS / "translit.tsv.gz"
    lines = [f"{c}\t{f}\t{k}\t{v:.1f}\n" for (c, f, k), v in sorted(counts.items()) if v >= MIN_COUNT]
    with target.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as out:
        out.write("".join(lines).encode("utf-8"))
    print(len(lines), "statistics,", target.stat().st_size, "bytes")


def estimate(counts):
    """Interpolate next-letter statistics with the letter's overall behaviour."""
    pair_total = defaultdict(float)
    char_total = defaultdict(float)
    char_counts = defaultdict(float)
    for (char, follow, chunk), value in counts.items():
        pair_total[char, follow] += value
        char_total[char] += value
        char_counts[char, chunk] += value
    return {(char, follow, chunk):
            (value + BACKOFF * char_counts[char, chunk] / char_total[char]) / (pair_total[char, follow] + BACKOFF)
            for (char, follow, chunk), value in counts.items()}


if __name__ == "__main__":
    main()
