#!/usr/bin/env python3
"""Reproducibly prepare separately licensed Urdu candidate lexicons.

Download the upstream Urdu ZIP from the URL in language/NOTICE.md. This script
uses train data only and checks the published archive hash. No network, runtime
downloads, or executable archive contents are required by the editor.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import gzip
import json
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nexapage.urdu import URDU_TOKEN, normalise_roman, normalise_urdu

ARCHIVE_SHA256 = "5d2b06eccefdfa457b27c03120aec2131e1316368d3439631396f7d3defb7e3a"
CHUNK = 20000

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"nexapage/assets/language/aksharantar")
    args = parser.parse_args()
    assert sha256(args.archive.read_bytes()).hexdigest() == ARCHIVE_SHA256, "Unexpected upstream archive"
    # Validate mined candidates against the existing dictionary; mined text
    # is often names/concatenations/typos, so never add it to proofing data.
    with gzip.open(ROOT/"nexapage/assets/language/ur.dic.gz","rt",encoding="utf-8-sig") as f:
        next(f,None)
        known = {normalise_urdu(line.strip().split("/",1)[0]) for line in f}
    pairs = defaultdict(dict)
    with zipfile.ZipFile(args.archive) as z, z.open("urd_train.json") as f:
        for line in f:
            record = json.loads(line)
            src = record["source"]
            if src not in {"Dakshina","IndicCorp"}:
                continue
            key = normalise_roman(record["english word"])
            word = normalise_urdu(record["native word"])
            if not (re.fullmatch("[a-z]{2,40}",key) and len(word)>=2 and URDU_TOKEN.fullmatch(word)):
                continue
            score = record["score"]
            if src == "IndicCorp" and (word not in known or score is None or score < -0.22):
                continue
            value = int(round(score * 1000)) if score is not None else 0
            pairs[src][(key,word)] = max(value,pairs[src].get((key,word),-100000))
    args.output.mkdir(parents=True,exist_ok=True)
    for src, records in sorted(pairs.items()):
        all_pairs=sorted(records.items())
        for index in range(0,len(all_pairs),CHUNK):
            path=args.output/f"{src.lower()}-{index//CHUNK+1:02d}.tsv.gz"
            with path.open("wb") as raw, gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as out:
                for (key,word),score in all_pairs[index:index+CHUNK]:
                    out.write(f"{key}\t{word}\t{score}\n".encode("utf-8"))
        print(src, len(records), "pairs,",len({k for k,_ in records}),"Roman forms")
    union=set().union(*(set(r) for r in pairs.values()))
    print("Combined:",len(union),"distinct pairs,",len({k for k,_ in union}),"Roman forms")

if __name__ == "__main__":
    main()
