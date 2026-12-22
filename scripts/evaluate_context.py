#!/usr/bin/env python3
"""Evaluate constructed ambiguity cases against a separate Urdu sentence set.

Pass an unmodified per-language Tatoeba Urdu TSV.bz2 export. Only aggregate
counts are printed; source sentences are not bundled or used for model training.
This is an ambiguity-ranking check, not representative transliteration accuracy.
"""
import argparse
import bz2
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nexapage.urdu import language, URDU_TOKEN, normalise_urdu

GROUPS={
    "ke":("کے","کہ"), "naye":("نئے","نے"), "taref":("تعریف","طرف","تعارف"),
    "tek":("تک","ٹھیک","ٹیک"), "sher":("شیر","شعر"), "aam":("عام","آم"),
    "hal":("حل","حال","ہل"), "haal":("حال","ہال"), "per":("پر","پیر","پڑ"), "aman":("امن","امان"),
}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus",type=Path)
    args=parser.parse_args()
    engine=language();stats=defaultdict(Counter)
    with bz2.open(args.corpus,"rt",encoding="utf-8") as source:
        for line in source:
            fields=line.rstrip("\n").split("\t",2)
            if len(fields)!=3:continue
            text=normalise_urdu(fields[2])
            for m in URDU_TOKEN.finditer(text):
                for key,choices in GROUPS.items():
                    if m.group() not in choices:continue
                    baseline=engine.lookup(key)
                    result=engine.lookup_contextual(key,before=text[:m.start()],after=text[m.end():])
                    stat=stats[key];stat["n"]+=1
                    stat["baseline_correct"]+=int(bool(baseline.choices) and baseline.choices[0]==m.group())
                    stat["context_correct"]+=int(bool(result.choices) and result.choices[0]==m.group())
                    if result.automatic:
                        stat["auto"]+=1
                        stat["auto_correct"]+=int(result.choices[0]==m.group())
    total=Counter()
    for key,count in sorted(stats.items()):
        print(key,dict(count));total.update(count)
    print("TOTAL",dict(total))

if __name__=="__main__":main()
