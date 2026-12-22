"""Compact offline Urdu contextual candidate ranker.

The model contains trained aggregate unigram, bigram and trigram counts from
licensed Urdu text. It ranks only existing transliteration candidates; it
does not invent spellings or alter earlier document text.
"""
from __future__ import annotations
from dataclasses import dataclass
import gzip
import json
import math
from pathlib import Path

@dataclass(frozen=True)
class ContextRank:
    choices: tuple[str, ...]
    margin: float = 0.0
    left_count: int = 0
    right_count: int = 0
    left_trigram: int = 0
    bridge_count: int = 0
    right_trigram: int = 0
    observed: bool = False

    @property
    def strong_two_sided(self):
        # Absence from the compact pruned model is not proof of invalidity.
        # Require positive support on both sides and a real score separation.
        return self.margin >= 2.0 and self.left_count >= 6 and self.right_count >= 6 and self.bridge_count >= 3

    @property
    def strong_left(self):
        return self.margin >= 2.2 and self.left_count >= 30 and self.left_trigram >= 8

class ContextModel:
    def __init__(self, directory: Path):
        directory=Path(directory)
        self.unigram: dict[str,int]={}
        self.bigram: dict[tuple[str,str],int]={}
        self.trigram: dict[tuple[str,str,str],int]={}
        self.metadata={}
        path=directory/"metadata.json"
        if path.exists():
            self.metadata=json.loads(path.read_text(encoding="utf-8"))
        for prefix,n,table in (("uni",1,self.unigram),("bi",2,self.bigram),("tri",3,self.trigram)):
            for path in sorted(directory.glob(prefix+"-*.tsv.gz")):
                with gzip.open(path,"rt",encoding="utf-8") as source:
                    for line in source:
                        fields=line.rstrip("\n").split("\t")
                        if len(fields)!=n+1:continue
                        words=fields[:-1]
                        count=int(fields[-1])
                        table[words[0] if n==1 else tuple(words)]=count

    def rank(self, candidates: tuple[str,...], left: tuple[str,...], right: tuple[str,...]) -> ContextRank:
        if not candidates or not (left or right):return ContextRank(candidates)
        scores=[]
        for i,value in enumerate(candidates):
            words=tuple(value.split())
            if not words:continue
            first,last=words[0],words[-1]
            l=self.bigram.get((left[-1],first),0) if left else 0
            r=self.bigram.get((last,right[0]),0) if right else 0
            lt=self.trigram.get((left[-2],left[-1],first),0) if len(left)>=2 else 0
            bridge=self.trigram.get((left[-1],first,right[0]),0) if left and right and len(words)==1 else 0
            rt=self.trigram.get((last,right[0],right[1]),0) if len(right)>=2 else 0
            # Absolute observed counts are useful for P(word|left).
            # Right evidence is tempered by candidate frequency, so ubiquitous
            # particles do not always beat rare but appropriate content words.
            right_score=math.log1p(r)
            if r:
                right_score-=0.14*math.log1p(self.unigram.get(last,0))
            score=(math.log1p(l)+right_score+
                   1.30*math.log1p(lt)+1.45*math.log1p(bridge)+1.10*math.log1p(rt)-0.28*i)
            scores.append((score,i,value,l,r,lt,bridge,rt))
        if not scores:return ContextRank(candidates)
        scores.sort(key=lambda x:(-x[0],x[1]))
        top=scores[0]
        observed=any(top[3:])
        if not observed:return ContextRank(candidates)
        margin=top[0]-scores[1][0] if len(scores)>1 else top[0]
        return ContextRank(tuple(x[2] for x in scores),margin,*top[3:],observed=True)
