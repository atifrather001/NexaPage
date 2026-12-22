#!/usr/bin/env python3
"""Build a compact, offline Urdu context model from a pinned Wikipedia snapshot.

Training only: pip install pyarrow. No PyArrow or Wikipedia download is required
by the packaged app. The generated assets contain aggregate word counts, not
source articles. See the language data NOTICE for provenance.
"""
from collections import Counter
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nexapage.urdu import URDU_TOKEN, normalise_urdu, curated_vocabulary

ARCHIVE_SHA256="f711c56af77a88ea8036282c9c49243d0319fe0ddf08ea4e88800d0482d6f8d0"
FOCUS=set("نے نئے کی کے کہ تک ٹھیک ٹیک طرف تعریف تعارف شعر شیر عام آم حل حال ہل ہال پیر پر پڑ سچ سوچ سوچا امن امان اب آپ ہوں ہو ہیں ہے یہ وہ میں بھی ہی تو جب کبھی کب کہاں یہاں وہاں".split())
CHUNK=16000

def write_rows(output, name, rows):
    rows=sorted(rows)
    for i in range(0,len(rows),CHUNK):
        with (output/f"{name}-{i//CHUNK+1:02d}.tsv.gz").open("wb") as out, gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0) as z:
            for words,count in rows[i:i+CHUNK]:
                z.write(("\t".join((*words,str(count)))+"\n").encode())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/"nexapage/assets/language/context")
    parser.add_argument("--max-tokens",type=int,default=6000000)
    args=parser.parse_args()
    assert hashlib.file_digest(args.parquet.open("rb"),"sha256").hexdigest()==ARCHIVE_SHA256,"Unexpected source archive"
    import pyarrow.parquet as pq
    freq=[]
    for line in (ROOT/"nexapage/assets/language/urdu_frequency.txt").read_text().splitlines():
        try:w,n=line.rsplit(" ",1);freq.append((int(n),normalise_urdu(w)))
        except ValueError:continue
    freq.sort(reverse=True)
    familiar={w for _,w in freq}
    common={w for _,w in freq[:450]}
    curated,_=curated_vocabulary()
    familiar.update(w for entries in curated.values() for val in entries for w in URDU_TOKEN.findall(normalise_urdu(val)))
    familiar.update(FOCUS)
    unigram=Counter();bigram=Counter();trigram=Counter()
    n=documents=0
    source=pq.ParquetFile(args.parquet)
    for batch in source.iter_batches(batch_size=256,columns=["id","text"]):
        ids,articles=(col.to_pylist() for col in batch.columns)
        for aid,text in zip(ids,articles):
            # Deterministic held-out articles; process a sample across the
            # corpus, not raw source sentences in the distributed application.
            if int(aid)%5 in {0,4}:continue
            if n>=args.max_tokens:break
            documents+=1
            for line in normalise_urdu(text).splitlines():
                previous=[];end=0
                for m in URDU_TOKEN.finditer(line):
                    if line[end:m.start()].strip():previous=[]
                    w=m.group();end=m.end()
                    if len(w)>32:previous=[];continue
                    unigram[w]+=1;n+=1
                    if previous:
                        p=previous[-1]
                        if w in familiar and p in familiar:bigram[(p,w)]+=1
                        if len(previous)==2:
                            pp=previous[0]
                            if pp in familiar and p in familiar and w in familiar and (w in FOCUS or p in FOCUS or pp in FOCUS or pp in common and p in common and w in common):
                                trigram[(pp,p,w)]+=1
                    previous=(previous+[w])[-2:]
            if documents%2000==0:print(f"Processed {documents:,} articles, {n:,} tokens",flush=True)
        if n>=args.max_tokens:break
    # Keep most frequent general collocations and a bounded set of more
    # diagnostic transitions around known lexical ambiguities.
    def select(counter,top,focus_top):
        ordered=sorted(((key,c) for key,c in counter.items() if c>=3),key=lambda x:(-x[1],x[0]))
        out=dict(ordered[:top])
        for key,c in [item for item in ordered if any(w in FOCUS for w in item[0])][:focus_top]:
            out[key]=c
        return list(out.items())
    bi=select(bigram,60000,55000);tri=select(trigram,28000,35000)
    model_words={w for words,_ in bi+tri for w in words}
    uni=[((w,),unigram[w]) for w in model_words]
    args.output.mkdir(parents=True,exist_ok=True)
    write_rows(args.output,"uni",uni);write_rows(args.output,"bi",bi);write_rows(args.output,"tri",tri)
    metadata={"source_sha256":ARCHIVE_SHA256,"articles":documents,"training_tokens":n,
              "unigrams":len(uni),"bigrams":len(bi),"trigrams":len(tri),
              "minimum_ngram_count":3,"max_tokens":args.max_tokens}
    (args.output/"metadata.json").write_text(json.dumps(metadata,indent=2)+"\n")
    print(json.dumps(metadata,indent=2),flush=True)

if __name__=="__main__":main()
