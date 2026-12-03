#!/usr/bin/env python3
"""Étape 1 : PDF Liturgia Horarum -> lignes annotées (JSONL).

Chaque ligne de sortie est une page : {"p": index, "side": [...], "lines": [[x, y, spans], ...]}
avec spans = [[texte, couleur, taille, police], ...]. Le bandeau latéral est isolé dans "side".
Usage : extract_lines.py <pdf> <sortie.jsonl>
"""
import json, sys, pymupdf

SIDE_X = 860
COLORS = {0x000000: "k", 0xE5007D: "r", 0xF7323F: "r", 0xFFFFFF: "w"}

def fix(t):
    for a, b in (("´æ", "ǽ"), ("´y", "ý"), ("´œ", "œ́"), ("´Æ", "Ǽ"), (" ", " ")):
        t = t.replace(a, b)
    return t

doc = pymupdf.open(sys.argv[1])
with open(sys.argv[2], "w") as out:
    for i, page in enumerate(doc):
        side, lines = [], []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                x, y = l["bbox"][0], l["bbox"][1]
                spans = [[fix(s["text"]), COLORS.get(s["color"], hex(s["color"])), round(s["size"], 1), s["font"].split("+")[-1]]
                         for s in l["spans"] if s["text"]]
                txt = "".join(s[0] for s in spans).strip()
                if not txt:
                    continue
                if x > SIDE_X:
                    if y < 225:
                        side.append((y, txt))
                else:
                    lines.append([round(x), round(y), spans])
        lines.sort(key=lambda r: (r[1], r[0]))
        out.write(json.dumps({"p": i, "side": [t for _, t in sorted(side)], "lines": lines}, ensure_ascii=False) + "\n")
