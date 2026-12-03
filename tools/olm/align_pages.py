#!/usr/bin/env python3
"""Correspondance des pages entre le scan A et le scan C (par similarité de vocabulaire).
Usage : align_pages.py <A.json> <C.json> <sortie.json>  -> {pageA: pageC}"""
import sys, json, re, collections
A, C = [json.load(open(p)) for p in sys.argv[1:3]]
def bag(P): return {w.lower() for l in P for _, _, t in l[1] for w in re.findall(r"[A-Za-z]{5,}", t)}
a, c = [bag(p) for p in A], [bag(p) for p in C]
raw = {}
for i, x in enumerate(a):
    if len(x) < 15: continue
    best = max(range(max(0, i - 10), min(len(c), i + 60)), key=lambda j: len(x & c[j]) / (1 + len(x | c[j])))
    if len(x & c[best]) > 0.35 * len(x): raw[i + 1] = best + 1
sh = collections.Counter(v - k for k, v in raw.items()); print(sh.most_common(6))
out, cur = {}, None
for i in range(1, len(A) + 1):
    near = collections.Counter(raw[j] - j for j in range(i - 4, i + 5) if j in raw)
    if near: cur = near.most_common(1)[0][0]
    if cur is not None: out[i] = i + cur
json.dump(out, open(sys.argv[3], "w"))
p = None
for k, v in out.items():
    if v - k != p: print("à partir de A", k, "décalage", v - k); p = v - k
