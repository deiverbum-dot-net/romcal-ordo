#!/usr/bin/env python3
"""Étape 1 (OLM) : mots + coordonnées -> lignes, dans un format commun aux trois OCR.
Usage : words.py bbox <fichier.bbox.html> <sortie.json>
        words.py tsv  <dossier_tsv>       <sortie.json>
Sortie : liste de pages ; page = liste de lignes ; ligne = [y, [[x0, x1, mot], ...]] avec x,y entre 0 et 1.
"""
import sys, re, json, glob, html

def lines_of(words, W, H):
    words = [w for w in words if w[4].strip()]
    words.sort(key=lambda w: (w[1] + w[3]) / 2)
    lines = []
    for x0, y0, x1, y1, t in words:
        c, h = (y0 + y1) / 2, y1 - y0
        for l in reversed(lines[-4:]):
            if abs(l["c"] - c) < 0.011 * H / 2 + 0.0:
                l["w"].append((x0, x1, t)); l["n"] += 1; l["c"] += (c - l["c"]) / l["n"]; break
        else:
            lines.append(dict(c=c, n=1, w=[(x0, x1, t)]))
    return [[round(l["c"] / H, 4), [[round(a / W, 4), round(b / W, 4), t] for a, b, t in sorted(l["w"])]] for l in lines]

def bbox(path):
    pages, words, W, H = [], [], 1, 1
    for s in open(path, encoding="utf8", errors="replace"):
        m = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', s)
        if m: W, H, words = float(m[1]), float(m[2]), []
        m = re.search(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*)</word>', s)
        if m: words.append((float(m[1]), float(m[2]), float(m[3]), float(m[4]), html.unescape(m[5])))
        if "</page>" in s: pages.append(lines_of(words, W, H))
    return pages

def tsv(d):
    pages = []
    for f in sorted(glob.glob(d + "/*.tsv")):
        words, W, H = [], 1, 1
        for r in open(f, encoding="utf8").read().split("\n")[1:]:
            c = r.split("\t")
            if len(c) < 12: continue
            x, y, w, h = map(int, c[6:10])
            if c[0] == "1": W, H = w, h
            if c[0] == "5": words.append((x, y, x + w, y + h, c[11]))
        pages.append(lines_of(words, W, H))
    return pages

out = bbox(sys.argv[2]) if sys.argv[1] == "bbox" else tsv(sys.argv[2])
json.dump(out, open(sys.argv[3], "w"), ensure_ascii=False)
print(len(out), "pages", sum(map(len, out)), "lignes")
