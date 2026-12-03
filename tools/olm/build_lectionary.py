#!/usr/bin/env python3
"""Étape 4 (OLM) : olm.auto.json + corrections relues -> data/lectionary.json
Usage : build_lectionary.py <olm.auto.json> <corrections.txt> <idx.json> <nov.txt> <sortie.json>
"""
import sys, re, json, collections
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import importlib.util
src = open(__file__.rsplit("/", 1)[0] + "/merge_olm.py", encoding="utf8").read().replace("\nmain()\n", "\n")
M = {"__file__": __file__}; exec(compile(src, "merge", "exec"), M)
M["load_nov"](sys.argv[4])
auto = {r["n"]: r for r in json.load(open(sys.argv[1]))}
idx = json.load(open(sys.argv[3]))
BOOKRE = re.compile(r"^((?:[1-3] )?[A-Z][a-z]+)\s+(\d+)([AB]?)\s*,\s*(.+)$")
def tidy(v):
    v = re.sub(r"\s*[–—]\s*", "–", v); v = re.sub(r"(\d) ([a-k])\b(?! et)", r"\1\2", v)
    v = re.sub(r"(\d)–(\d+)(?!\d*,)(?=$|[.; a-k])", r"\1-\2", v)      # tiret simple dans un même chapitre
    v = re.sub(r"([a-k]) ?- ?", r"\1-", v); v = re.sub(r"\s+", " ", v)
    return v.strip(" .,;")
def ref(book, ch, v, part=""):
    return f"{book} {ch}{part}, {tidy(v)}"
def parse(s):
    m = BOOKRE.match(s.strip())
    if not m: raise SystemExit("réf illisible : " + s)
    return ref(m[1], m[2], m[4], m[3])
out = {}
for n, r in auto.items():
    L, reader = [], []
    for i, it in enumerate(r["items"]):
        slot = it["slot"]
        if slot in ("L?", None) or (n < 700 and slot == "L2" and it["col"]): slot = "L1" if slot else None
        if it["slot"] == "L1" and it["book"] == "Ps": slot = "PS"
        if n == 168 and slot == "L?": slot = "L1"
        e = dict(slot=slot, ref=ref(it["book"], it["ch"], it["v"]) if it.get("v") else None)
        pre = it["pre"].strip(".) ")
        if it["col"]: e["year"] = it["col"]
        if pre in ("A", "B", "C"): e["year"] = pre
        if pre.lower() == "vel" or n in (519, 520, 559, 572, 603, 607, 636, 639, 543) and any(x["slot"] == slot for x in L) : e["alt"] = True
        # formes brèves
        for k in "ACB":
            h = re.split("«|<<", it["raw"].get(k, ""))[0]
            m = re.search(r"longior\)+ ?vel (.*?)\(? ?brev", h.replace("¶", " ")) or re.search(r"¶vel (.*?)\(brev", h)
            if m:
                sys.modules.setdefault("_", None)
                from parse_olm import norm_verses
                b, _ = norm_verses(m[1].strip(" (")); b = tidy(b)
                if re.match(r"^[\d, .a-k–-]+$", b): e["short"] = b; break
        if it.get("see"): e["see"] = it["see"]
        hit = idx.get(f"{n}/{i}", 0)
        e["check"] = "index" if hit else "ocr" if it["sure"] else "doubt"
        L.append(e)
    # doublons sans référence
    L = [e for e in L if e["ref"] or not any(x["slot"] == e["slot"] and x["ref"] for x in L)]
    out[str(n)] = L
used = 0
for ln in open(sys.argv[2], encoding="utf8"):
    ln = ln.split("#")[0].strip()
    if not ln: continue
    m = re.match(r"^(\S+) ! (.*)$", ln)
    if m:
        L = []
        for part in m[2].split(" ; "):
            h, rest = part.strip().split(" ", 1)
            e = dict(slot=None)
            if h.isdigit(): e["item"] = int(h)
            else:
                sl, _, y = h.partition("."); e["slot"] = sl
                if y.isdigit(): e["step"] = int(y)
                elif y: e["year"] = y
            rest = rest.strip()
            if rest[0] == "~": e["alt"] = True; rest = rest[1:]
            if rest[0] == "+": e["and"] = True; rest = rest[1:]
            a, _, b = rest.partition(" / ")
            e["ref"] = parse(a)
            if b: e["short"] = tidy(b)
            e["check"] = "read"; L.append(e)
        out[m[1]] = L; used += 1; continue
    m = re.match(r"^(\S+) -([A-Z0-9]+) (.*)$", ln)
    if m:
        k = len(out[m[1]]); out[m[1]] = [e for e in out[m[1]] if e["ref"] != parse(m[3])]
        if len(out[m[1]]) == k: print("suppression sans effet", ln)
        used += 1; continue
    m = re.match(r"^(\S+) (L1|L2|PS|AL|EV)(I{0,2}) = (.*)$", ln)
    if not m: raise SystemExit("ligne illisible : " + ln)
    n, sl, y, val = m.groups(); L = out[n]
    old = [e for e in L if e["slot"] == sl and (e.get("year") or "") == y]
    if not old and y: old = [e for e in L if e["slot"] == sl and not e.get("year")]
    pos = L.index(old[0]) if old else None
    new = []
    for q, v in enumerate(val.split(" | ")):
        a, _, b = v.partition(" / "); refs = a.split(" + ")
        for z, rr in enumerate(refs):
            e = dict(slot=sl, ref=parse(rr), check="read")
            if y: e["year"] = y
            if q: e["alt"] = True
            if z: e["and"] = True
            if b: e["short"] = tidy(b)
            new.append(e)
    L = [e for e in L if e not in old]
    if pos is None: L += new
    else: L[pos:pos] = new
    out[n] = L; used += 1
# 407/408/251/279 : second évangile propre à une année dominicale
for n, y in (("251", "C"), ("279", "A"), ("407", "A"), ("408", "A"), ("175", "A")):
    sl = "L1" if n == "175" else "EV"; es = [e for e in out[n] if e["slot"] == sl]
    if len(es) == 2: es[1]["sundayYear"] = y; es[1]["alt"] = True
for e in out["209"]:
    if e["slot"] == "EV" and e["ref"].startswith("Lc"): e["alt"] = True
# renvois aux communs : la liste relue du commun fait foi
diff = 0
for n, L in out.items():
    if not n[0].isdigit() or not 511 <= int(re.match(r"\d+", n)[0]) < 700: continue
    for e in L:
        s = e.get("see")
        if not s or not s[1]: continue
        tgt = out.get(str(s[0]), [])
        t = next((x for x in tgt if x.get("item") == s[1]), None)
        if t is None and all("item" not in x for x in tgt) and len(tgt) >= s[1]: t = tgt[s[1] - 1]
        if t and e["ref"] and t["ref"] != e["ref"]:
            if t["ref"].split(",")[0] == e["ref"].split(",")[0] or e["check"] == "doubt" and t["ref"].split(" ")[0] == e["ref"].split(" ")[0]:
                print("commun", n, e["ref"], "->", t["ref"], s, e["check"]); e["ref"] = t["ref"]; e["check"] = "common"; diff += 1
            else: print("commun ?", n, e["ref"], "vs", t["ref"], s, e["check"])
        elif t and e["ref"]: e["check"] = "common"
for n in range(701, 743):                       # numéros d'ordre dans les communs
    L = out[str(n)]
    for i, e in enumerate(L):
        e.pop("see", None); e.setdefault("item", i + 1)
# contrôle par la Nova Vulgata et tri
bad = 0; stat = collections.Counter()
SL = {"L1": "lectio-1", "PS": "psalmus", "L2": "lectio-2", "AL": "alleluia", "EV": "evangelium"}
ORDER = ["L1", "PS", "L2", "AL", "EV"]
for n, L in list(out.items()):
    num = int(re.match(r"\d+", n)[0])
    L = [e for e in L if e["ref"]]
    for e in L:
        e["slot"] = SL.get(e["slot"], e["slot"])
        b, c, v = re.match(r"^(.+?) (\d+[AB]?), (.*)$", e["ref"]).groups()
        if num < 744 and e["check"] == "doubt": e["check"] = "read"        # liste des doutes relue à l'œil
        e["verified"] = e["check"] != "doubt"
        if c[-1] in "AB": off = 8 if c[-1] == "B" else 0; c = c[:-1]; v = re.sub(r"\d+", lambda m: str(int(m[0]) + off), v)
        rr = M["parse_ranges"](b, int(c), re.sub(r"\b([a-z])-([a-z])\b", r"\1", v))
        if rr is None or not all(M["exists"](b, x, y) and M["exists"](b, z, w) for x, y, z, w in rr):
            if num < 744: print("NV ?", n, e["slot"], e["ref"], "" if rr is None else "verset absent")
            bad += 1; 
            if num >= 744: e["verified"] = False
        stat[e["check"]] += 1
    clean = []
    for e in L:
        d = {k: e[k] for k in ("slot", "item", "step", "year", "sundayYear", "ref", "short", "alt", "and", "verified") if e.get(k) is not None}
        if d["verified"]: d.pop("verified")
        if d not in clean: clean.append(d)
    out[n] = clean
out["419"] = [e for e in out["419"] if e["ref"] != "Iudc 2, 1-19"]        # doublon mal lu
# messes rituelles, votives et des défunts : sections, natures, numéros d'ordre, renvois
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sections
heads = json.load(open(os.path.join(os.path.dirname(sys.argv[1]), "olm.heads.json")))
meta = {}
out.setdefault("1003bis", [])
for e in out["62"]:                                  # veillée prolongée : seul le Ps 18 est une alternative
    if e.get("step"): e.pop("alt", None)
    if e.get("step") and e["ref"].startswith("Ps 18,"): e["alt"] = True
for n, L in out.items():
    if not n[0].isdigit(): continue
    num = int(re.match(r"\d+", n)[0])
    if n in sections.SEE: meta.setdefault(n, {})["see"] = sections.SEE[n]
    if num >= 743 and sections.section(num): meta.setdefault(n, {})["section"] = sections.section(num)
    if n in sections.SECTION_OF: meta[n]["section"] = sections.SECTION_OF[n]
    if n in sections.ALLELUIA_FROM: meta.setdefault(n, {})["alleluiaFrom"] = dict(olm=sections.ALLELUIA_FROM[n][0], item=sections.ALLELUIA_FROM[n][1])
    if L and all("slot" not in e for e in L):
        sl = sections.nature(heads.get(n), [e["ref"] for e in L], num)
        if sl is None or (sl in ("lectio-vt", "lectio-nt") and num < 701): print("nature ?", n, heads.get(n), [e["ref"] for e in L][:4])
        for i, e in enumerate(L):
            if sl: e["slot"] = sl
            e.setdefault("item", i + 1)
    for e in L:
        if num in (771, 777, 819): e.pop("verified", None)         # relus sur l'image
# Décret de 2018 (Marie, Mère de l'Église), postérieur à l'OLM 1981
out["mater-ecclesiae"] = [dict(slot="lectio-1", ref="Gen 3, 9-15. 20"), dict(slot="lectio-1", ref="Act 1, 12-14", alt=True), dict(slot="psalmus", ref="Ps 86, 1-2. 3 et 5. 6-7"), dict(slot="evangelium", ref="Io 19, 25-34")]
for n, L in out.items():
    if any("slot" not in e for e in L): print("sans nature", n, [e for e in L if "slot" not in e][:2])
def dump(d, path):
    """One entry per line: easy to read, small Git diffs."""
    J = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    with open(path, "w", encoding="utf8") as f: f.write("{\n" + ",\n".join(J(k) + ":" + J(v) for k, v in d.items()) + "\n}\n")
dump(meta, os.path.join(os.path.dirname(sys.argv[5]), "lectionary.meta.json"))
dump(dict(sorted(out.items(), key=lambda kv: (int((re.match(r"\d+", kv[0]) or ["9999"])[0]), kv[0]))), sys.argv[5])
print("corrections", used, "| communs repris", diff, "| contrôles", dict(stat), "| refs hors NV", bad, "| formulaires", len(out))
