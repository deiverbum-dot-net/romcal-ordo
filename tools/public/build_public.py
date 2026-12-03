"""Public indexes: hymns, patristic readings, and antiphons that are word for word in the Vulgate.
Usage: build_public.py <hours.json> <hours.texts.json> <bodies.la.json> <vulgate.txt> <out dir>"""
import json, re, sys, unicodedata, collections
H, T, B = (json.load(open(x)) for x in sys.argv[1:4]); out = sys.argv[5]
def n(x):
    x = unicodedata.normalize("NFD", x.lower().replace("æ", "ae").replace("ǽ", "ae").replace("œ", "oe").replace("j", "i"))
    x = "".join(c for c in x if not unicodedata.combining(c)).replace("æ", "ae").replace("œ", "oe")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", x)).strip()
V = " " + n(" ".join(re.sub(r"^[^:]*:\d+ ", "", l) for l in open(sys.argv[4], encoding="utf8", errors="replace"))) + " "
hy, pa, an = {}, {}, {}
for k, o in T.items():
    for hn, L in o["hours"].items():
        i = -1
        for e in L:
            if e["type"] == "rubrica": continue
            i += 1; loc = f"{k}|{hn}|{i}"
            if e["type"] == "hymnus" and e.get("incipit"):
                b = B.get(loc); d = hy.setdefault(re.sub(" ", "-", n(e["incipit"])), dict(incipit=e["incipit"], uses=[]))
                d["uses"].append(loc + (f"|{e['when']}" if e.get("when") else ""))
                if b:
                    d["stanzas"] = len(b["stanzas"]); d["doxology"] = any(s.get("doxology") for s in b["stanzas"])
                    w = [s["when"] for s in b["stanzas"] if s.get("when")]
                    if w: d["variableStanzas"] = w
            elif e["type"] == "lectio-altera" and e.get("incipit"):
                d = pa.setdefault(n(e["incipit"])[:60].strip().replace(" ", "-"), dict(author=e.get("author"), source=e.get("source"), incipit=e["incipit"], uses=[])); d["uses"].append(loc)
            elif e["type"] in ("antiphona", "antiphona-evangelica") and isinstance(e.get("text"), str):
                s = re.sub(r" ?allelu[iy]a", "", n(re.sub(r"\(T\. ?P[^)]*\)", "", e["text"]))).strip()
                if len(s.split()) >= 3 and f" {s} " in V: an[loc] = re.sub(r"\s+", " ", e["text"]).strip()
# Pointers ("Agnes, ut ad Laudes"): join the full hymn, first in the same office, then anywhere if only one fits
for k in [k for k, d in hy.items() if "stanzas" not in d]:
    q = re.split(r"(?i)\b(ut ad|de communi|ante |vel |pro )|[,(\d]", hy[k]["incipit"])[0] if not re.match(r"(?i)ante|pro ", hy[k]["incipit"]) else ""
    q = re.sub(" ", "-", n(q)).strip("-")
    if not q: continue
    c = [x for x in hy if x != k and "stanzas" in hy[x] and x.startswith(q)]
    own = [x for x in c if {u.split("|")[0] for u in hy[x]["uses"]} & {u.split("|")[0] for u in hy[k]["uses"]}]
    c = own if len(own) == 1 else c
    if len(c) == 1: hy[c[0]]["uses"] += hy.pop(k)["uses"]
for k in [k for k, d in hy.items() if re.match(r"(?i)(ante |pro |feria |dominica |ut ad|ii\b)", d["incipit"])]: print("not a hymn:", hy.pop(k)["incipit"])
def dump(d, path):
    """One entry per line: easy to read, small Git diffs."""
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    with open(path, "w", encoding="utf8") as f: f.write("{\n" + ",\n".join(J(k) + ":" + J(v) for k, v in d.items()) + "\n}\n")
def w(f, d): dump(d, f"{out}/{f}")
w("hymns.json", dict(sorted(hy.items()))); w("patristic.json", dict(sorted(pa.items()))); w("antiphons.vulgate.json", an)
print("hymns", len(hy), "with doxology", sum(bool(d.get("doxology")) for d in hy.values()), "| patristic", len(pa), "| antiphons", len(an), "distinct", len(set(an.values())))
