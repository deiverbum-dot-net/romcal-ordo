#!/usr/bin/env python3
"""Contrôle (OLM) : confronte les références à l'INDEX imprimé en fin de volume.
Usage : check_index.py <olm.json> <A.json> <B.json> <C.json> <sortie.json>
Pour chaque lecture (hors psaumes et alléluias) : existe-t-il une ligne de l'index
portant les mêmes versets ET le même numéro de formulaire ?
"""
import sys, re, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from parse_olm import digits
def nrm(v):
    v = v.replace("–", "-").replace("—", "-")
    v = re.sub(r"(?<=[\d.\-, ])[rlIi:](?=[\d.\-, a-k]|$)|^[rlIi:](?=[\d.\-, ]|$)", "1", v)
    v = re.sub(r"(?<=\d)[rlIi]", "1", v); v = re.sub(r"[oO](?=\d)|(?<=\d)[oO]", "0", v)
    return re.sub(r"[^0-9a-k,;-]", "", v.replace("et", "").replace("g", "9").replace("s", "5"))
def load(p, a, b):
    L = []
    for P in json.load(open(p))[a:b]:
        for y, ws in P:
            toks = [w[2] for w in ws]; xs = [w[0] for w in ws]
            # la référence est à gauche (x < 0.55), les numéros à droite
            left = " ".join(t for t, x in zip(toks, xs) if x < 0.54)
            right = " ".join(toks)
            nums = set()
            for t in re.findall(r"[0-9IlioOrsgq]{1,4}", right):
                d = digits(t.replace("q", "14"))
                if d.isdigit(): nums.add(int(d))
            m = re.match(r"^\W*(?:([0-9IlioOrsg:!]{1,3}), ?)?(.*)$", left)
            ch = digits(m[1]) if m[1] else None
            if L and len(L) > 2:                       # numéros rejetés à la ligne suivante
                L[-1][1].update(nums); L[-2][1].update(nums)
            for q in {left, m[2], left.split(" ")[0] , re.split(r"\s(?=\d{3})", left)[0], re.split(r"\s(?=\d{3})", m[2])[0]}: pass
            cut = re.split(r"\s(?=[0-9lIg]{3}(?:[ ,]|$))", left)[0]; cut2 = re.split(r"\s(?=[0-9lIg]{3}(?:[ ,]|$))", m[2])[0]
            L.append((nrm(cut2.replace("*", "")).strip(",;-"), nums, left))
            L.append((nrm(cut.replace("*", "")).strip(",;-"), nums, left))
    return L
def main():
    olm = json.load(open(sys.argv[1]))
    src = [load(sys.argv[2], 495, 568), load(sys.argv[3], 500, 600), load(sys.argv[4], 505, 578)]
    by = {}
    for k, L in enumerate(src):
        for v, nums, left in L:
            for n in nums: by.setdefault(n, []).append((k, v, left))
    ok = bad = 0; res = {}
    for r in olm:
        for i, it in enumerate(r["items"]):
            if it.get("v") is None or it["slot"] in ("PS", "AL") or it["book"] == "Ps": continue
            v = nrm(re.split(r" vel ", it["v"])[0]); full = nrm(f"{it['ch']}, {it['v']}")
            hit = {k for k, x, l in by.get(r["n"], []) if x in (v, full)}
            res[f"{r['n']}/{i}"] = len(hit)
            if hit: ok += 1
            else: bad += 1
    json.dump(res, open(sys.argv[5], "w")); print("confirmées par l'index", ok, "; non retrouvées", bad)
main()
