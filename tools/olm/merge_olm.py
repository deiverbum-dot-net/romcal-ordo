#!/usr/bin/env python3
"""Étape 3 (OLM) : fusion des trois OCR et contrôle par la Nova Vulgata.
Usage : merge_olm.py <olmA> <olmB> <olmC> <nov.txt> <sortie.json>

Pour chaque référence on rassemble les lectures des trois OCR et leurs corrections
plausibles, on écarte celles qui sont impossibles (verset inexistant, ordre décroissant),
puis on retient la mieux soutenue : votes des OCR + accord avec le texte cité par l'OLM.
"""
import sys, re, json, difflib, collections, itertools, unicodedata
sys.path.insert(0, __file__.rsplit("/", 1)[0])

NOV = {}   # (livre, chap) -> {verset: texte}
USFM = dict(zip("Gen Exo Lev Num Deu Jos Jdg Rut 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Neh Tob Jdt Est 1Ma 2Ma Job Psa Pro Ecc Sol Wis Sir Isa Jer Lam Bar Eze Dan Hos Joe Amo Oba Jon Mic Nah Hab Zep Hag Zec Mal Mat Mar Luk Joh Act Rom 1Co 2Co Gal Eph Phi Col 1Th 2Th 1Ti 2Ti Tit Phm Heb Jam 1Pe 2Pe 1Jo 2Jo 3Jo Jud Rev".split(),
    "Gen|Ex|Lev|Num|Deut|Ios|Iudc|Ruth|1 Sam|2 Sam|1 Reg|2 Reg|1 Par|2 Par|Esd|Neh|Tob|Iudt|Est|1 Mac|2 Mac|Iob|Ps|Prov|Eccle|Cant|Sap|Sir|Is|Ier|Lam|Bar|Ez|Dan|Os|Ioel|Am|Abd|Ion|Mich|Nah|Hab|Soph|Agg|Zach|Mal|Mt|Mc|Lc|Io|Act|Rom|1 Cor|2 Cor|Gal|Eph|Phil|Col|1 Thess|2 Thess|1 Tim|2 Tim|Tit|Philem|Hebr|Iac|1 Petr|2 Petr|1 Io|2 Io|3 Io|Iudae|Ap".split("|")))
ALT = {"Phil": "Phil"}
def load_nov(p):
    unk = collections.Counter()
    for s in open(p, encoding="utf8", errors="replace"):
        m = re.match(r"^(\d? ?[A-Za-z]+) (\d+):(\d+)([a-z]?) (.*)$", s)
        if not m: continue
        b = USFM.get(m[1].replace(" ", ""))
        if not b: unk[m[1]] += 1; continue
        d = NOV.setdefault((b, int(m[2])), {})
        d[int(m[3])] = d.get(int(m[3]), "") + " " + m[5]
    if unk: print("livres inconnus", unk)

def hebrew(ps, v=1):
    """psaume Vulgate -> (psaume hébreu, décalage de verset)"""
    if ps <= 8: return ps, 0
    if ps == 9: return (9, 0) if v <= 21 else (10, -21)
    if ps <= 112: return ps + 1, 0
    if ps == 113: return (114, 0) if v <= 8 else (115, -8)
    if ps == 114: return 116, 0
    if ps == 115: return 116, 0      # versets numérotés 10-19 dans la Vulgate
    if ps <= 145: return ps + 1, 0
    if ps in (146, 147): return 147, 0
    return ps, 0
def exists(b, c, v):
    if b == "Ps":
        if c > 150: return False
        hb, dv = hebrew(c, v); return (v + dv) in NOV.get((b, hb), {})
    return v in NOV.get((b, c), {})
def text(b, c, v):
    if b == "Ps":
        hb, dv = hebrew(c, v); return NOV.get((b, hb), {}).get(v + dv, "")
    return NOV.get((b, c), {}).get(v, "")

def parse_ranges(book, ch, v):
    """'1-6; 2, 3. 5-7' -> [(c1, v1, c2, v2)] ou None si malformé"""
    s = v.replace("–", "-").replace(" et ", ". ")
    s = re.sub(r"\s", "", s)
    out, c = [], ch
    for part in s.split(";"):
        m = re.match(r"^(\d+),(.*)$", part)
        rest = part
        if m and out: c, rest = int(m[1]), m[2]
        elif m and not out and part is not None and False: pass
        for p in rest.split("."):
            if p == "": return None
            mm = re.match(r"^(\d+)([a-k]*)(?:-(?:(\d+),)?(\d+)([a-k]*))?$", p)
            if not mm: return None
            if mm[4] and not mm[3] and mm[4] == mm[1] and not (mm[2] and mm[5]): return None
            v1 = int(mm[1]); c2 = int(mm[3]) if mm[3] else c; v2 = int(mm[4]) if mm[4] else v1
            out.append((c, v1, c2, v2)); c = c2
    return out
DESC = []
def valid(book, rr):
    DESC.clear()
    prev = None
    for c1, v1, c2, v2 in rr:
        if not exists(book, c1, v1) or not exists(book, c2, v2): return False
        if (c2, v2) < (c1, v1): return False
        if prev and book != "Ps" and (c1, v1) <= prev and not book in ("Sir", "Est", "Dan"): DESC.append(1)
        prev = (c2, v2)
        if c2 - c1 > 1: return False
        if c1 == c2 and v2 - v1 > 85: return False
    return True
def rtext(book, rr):
    out = []
    for c1, v1, c2, v2 in rr:
        c, v = c1, v1
        while (c, v) <= (c2, v2) and len(out) < 250:
            t = text(book, c, v)
            if not t and not exists(book, c, v):
                if c < c2: c, v = c + 1, 1; continue
                v += 1; continue
            out.append(t); v += 1
    return " ".join(out)
def words(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode().replace("j", "i").replace("v", "u").replace("ae", "e").replace("oe", "e")
    return re.findall(r"[a-z]{3,}", s)
def overlap(q, t):
    """part des mots de q retrouvés (à peu près) dans t"""
    q = [w for w in q if len(w) >= 4]
    if len(q) < 2: return None
    T = set(words(t)); joined = "".join(words(t))
    pref = {w[:5] for w in T}
    return sum(1 for w in q if w in T or w[:5] in pref or (len(w) > 7 and w in joined)) / len(q)

SWAP = {"9": "3", "3": "9", "5": "3"}
def variants(book, ch, v):
    """corrections plausibles des confusions OCR (3/9, 1l, 0/6, chiffres parasites)"""
    res = {(ch, v)}
    chs = {ch}
    if len(ch) > 1 and ch[-1] == "1": chs.add(ch[:-1])
    if len(ch) > 1 and ch[0] in "39": chs.add(ch[1:])
    for i, d in enumerate(ch):
        for r in ("3" if d == "9" else "9" if d == "3" else ""): chs.add(ch[:i] + r + ch[i+1:])
    vs = {v}
    for m in re.finditer(r"\d", v):
        d = m.group()
        for r in {"9": "3", "3": "95", "5": "3", "8": "3", "0": "6", "7": "1", "4": "1", "1": "47"}.get(d, ""):
            vs.add(v[:m.start()] + r + v[m.end():])
    for m in re.finditer(r"\d{3}|\d{2}", v):                      # chiffre parasite (193 -> 13, 98 -> 8)
        g = m.group()
        for i in range(len(g)): vs.add(v[:m.start()] + g[:i] + g[i+1:] + v[m.end():])
    v2 = re.sub(r"(\d) (\d)", r"\1\2", v)                         # « 1 5 » -> « 15 »
    if v2 != v: vs.add(v2)
    v3 = re.sub(r"(\d[a-k]*)[,] (\d+[a-k]*)(?=$|[.\-;])", r"\1. \2", v) ; vs.add(v3)
    v4 = re.sub(r"(\d)([A-K]+)", lambda m: m[1] + m[2].lower(), v); vs.add(v4)
    for g in re.finditer(r"11", v): vs.add(v[:g.start()] + "1" + v[g.end():])
    v5 = re.sub(r"\b1([ga])([a-k])?", lambda m: "1" + ("9" if m[1] == "g" else "a") + (m[2] or ""), v); vs.add(v5)
    vs2 = set(vs)
    for x in list(vs2):
        y = re.sub(r"(\d) (\d)", r"\1\2", x); vs.add(y)
    return {(c, w) for c in chs for w in vs}

def clean_v(v):
    """sépare les renvois de fin : « 1-5, n. 716, 1 »"""
    n = re.search(r",? ?n?n?\. ?(\d{3,4}) ?,? ?(\d{1,2})?\.?$", v) or re.search(r", ?(\d{3,4}), ?(\d{1,2})$", v)
    see = None
    if n and int(n[1]) >= 173:
        see = [int(n[1]), int(n[2]) if n[2] else None]; v = v[:n.start()]
    v = v.replace(" ct ", " et ")
    v = re.sub(r"\[?gr\..*$", "", v)
    v = re.split(r"; ?(?:[1-3] )?[A-Z]", v)[0]
    v = re.sub(r"(?<![0-9a-k])[a-zA-Z]{2,}.*$", lambda m: m.group() if m.group().startswith(("et ", "vel")) else "", v)
    v = re.split(r" vel ", v)[0]
    v = re.sub(r"\.? et\b", " et", v); v = re.sub(r"-(\d+), (\d)", r"–\1, \2", v)
    v = re.sub(r"(\d[a-k]*) (\d)", r"\1. \2", v); v = v.replace(" ct ", " et "); v = re.sub(r"\.\.+", ".", v)
    v = re.sub(r"(\d)\. ([a-k]{1,4})(?=$|[.\-; ])", r"\1\2", v); v = re.sub(r"(\d[a-k]*),? ?et(?=\d)", r"\1 et ", v)
    v = re.sub(r"[^\d]*$", lambda m: m.group() if re.match(r"^[a-k]{1,5}$", m.group()) else "", v)
    v = re.sub(r"(\d)([a-k]{1,4})\. (?=[a-k]\b)", r"\1\2", v)
    return v.strip(), see

def body_title(raw):
    t = raw.replace("¶", " ")
    m = re.search(r"[«<](.*?)(?:»|>>|$)", t); title = m.group(1) if m else ""
    parts = raw.split("¶")
    return title, " ".join(parts[1:4])

def slotkey(it): return (it["slot"] or "?")[0:2]

def main():
    A, B, C = [{r["n"]: r for r in json.load(open(p))} for p in sys.argv[1:4]]
    load_nov(sys.argv[4])
    ALLN = sorted(set(A) | set(B) | set(C))
    def redistribute(S, G):
        """S a raté des numéros : ses lectures sont restées sous le numéro précédent."""
        moved = 0
        for p in sorted(S):
            run = []
            q = p + 1
            while q not in S and q in G: run.append(q); q += 1
            if not run or p not in G: continue
            a = [(n, it) for n in [p] + run for it in G[n]["items"] if it.get("ref")]
            items = S[p]["items"]; b = [it for it in items if it.get("ref")]
            key = lambda it: (it["ref"]["book"], it["ref"]["ch"][-2:])
            sm = difflib.SequenceMatcher(None, [key(x) for _, x in a], [key(x) for x in b], autojunk=False)
            owner = {}
            for i, j, l in sm.get_matching_blocks():
                for d in range(l): owner[id(b[j + d])] = a[i + d][0]
            cur, parts = p, {n: [] for n in [p] + run}
            for it in items:
                if id(it) in owner and owner[id(it)] >= cur: cur = owner[id(it)]
                parts[cur].append(it); moved += cur != p
            S[p]["items"] = parts[p]
            for n in run:
                if parts[n]: S[n] = dict(n=n, page=S[p]["page"], head="", two=G[n]["two"], items=parts[n])
        return moved
    print("réattribués B:", redistribute(B, A), "C:", redistribute(C, A))
    print("réattribués A:", redistribute(A, C))
    out, stat, doubts = [], collections.Counter(), []
    for n in range(1, 1027):
        src = [s.get(n) for s in (C, A, B)]
        if not any(src): stat["formulaire absent"] += 1; doubts.append((n, "ABSENT")); continue
        lists = []
        for s in src:
            lists.append([dict(it) for it in (s["items"] if s else []) if it.get("ref")])
        # alignement global (Needleman-Wunsch) sur la ressemblance des références
        def sim(x, y):
            rx, ry = x["ref"], y["ref"]
            sc = difflib.SequenceMatcher(None, f"{rx['book']} {rx['ch']}, {rx['v'][:24]}", f"{ry['book']} {ry['ch']}, {ry['v'][:24]}").ratio() * 2
            if rx["book"] != ry["book"]: sc -= 1.2
            if x["col"] != y["col"] and x["col"] and y["col"]: sc -= .6
            tx, ty = words(x["raw"])[:14], words(y["raw"])[:14]
            if tx and ty: sc += 1.5 * len(set(tx) & set(ty)) / max(1, min(len(set(tx)), len(set(ty)))) - .4
            if x["slot"] and y["slot"] and x["slot"] != y["slot"] and "L?" not in (x["slot"], y["slot"]): sc -= .4
            return sc - 1.1
        order = sorted(range(3), key=lambda k: -len(lists[k]))
        groups = [[(order[0], it)] for it in lists[order[0]]]
        for k in order[1:]:
            b = lists[k]; N, M = len(groups), len(b)
            if not M: continue
            SM = [[max(sim(g[1], y) for g in gr) for y in b] for gr in groups]
            H = [[0.0] * (M + 1) for _ in range(N + 1)]
            for i in range(N + 1):
                for j in range(M + 1):
                    if i == 0 and j == 0: continue
                    H[i][j] = max([H[i-1][j]] * (i > 0) + [H[i][j-1]] * (j > 0) + ([H[i-1][j-1] + SM[i-1][j-1]] if i and j else []))
            i, j, new = N, M, []
            while i or j:
                if i and j and abs(H[i][j] - (H[i-1][j-1] + SM[i-1][j-1])) < 1e-9: groups[i-1].append((k, b[j-1])); new.append(groups[i-1]); i -= 1; j -= 1
                elif i and abs(H[i][j] - H[i-1][j]) < 1e-9: new.append(groups[i-1]); i -= 1
                else: new.append([(k, b[j-1])]); j -= 1
            groups = new[::-1]
        rec = dict(n=n, page=(src[0] or src[2] or {}).get("page"), pageA=(src[1] or {}).get("page"), head=max((s["head"] for s in src if s), key=len), two=any(s["two"] for s in src if s), items=[])
        for g in groups:
            cands, see, exact = collections.defaultdict(float), collections.Counter(), collections.defaultdict(set)
            titles = []; 
            for k, it in g:
                r = it["ref"]; v, sn = clean_v(r["v"])
                if sn: see[tuple(sn)] += 1
                t, body = body_title(it["raw"]); titles.append((t, body))
                w = {0: 1.0, 1: 1.05, 2: 0.8}[k] * (0.9 if r["doubt"] else 1)
                for c2, v2 in variants(r["book"], r["ch"], v):
                    pen = 1.0 if (c2, v2) == (r["ch"], v) else 0.45
                    key = (r["book"], int(c2), re.sub(r"\s+", " ", v2).strip(" .,;"))
                    cands[key] = cands[key] + w * pen
                    if pen == 1: exact[key].add("CAB"[k])
            scored = []
            qt = max((words(t) for t, b in titles), key=len, default=[])
            qb = max((words(b) for t, b in titles), key=len, default=[])
            for (b, c, v), w in cands.items():
                rr = parse_ranges(b, c, v)
                if rr is None or not valid(b, rr): continue
                if DESC: w -= 0.2
                T = rtext(b, rr)
                o1, o2 = overlap(qt, T), overlap(qb[:14], T)
                e = max(x for x in (o1, o2, -1) if x is not None)
                scored.append((w + (1.2 * e if e >= 0 else 0), w, e, b, c, v))
            scored.sort(reverse=True)
            slots = collections.Counter(it["slot"] for _, it in g if it["slot"]); pres = [it["pre"] for _, it in g if it["pre"]]
            raws = {("CAB"[k]): it["raw"][:260] for k, it in g}
            item = dict(slot=slots.most_common(1)[0][0] if slots else None, col=g[0][1]["col"], pre=collections.Counter(pres).most_common(1)[0][0] if pres else "", src=len(g),
                        cf=sum(it["ref"]["cf"] for _, it in g) * 2 >= len(g), raw=raws)
            if see: item["see"] = see.most_common(1)[0][0]
            if scored:
                s, w, e, b, c, v = scored[0]
                second = next((z for z in scored[1:] if z[5] != v or z[4] != c or z[3] != b), None)
                margin = s - second[0] if second else 9
                # 3 et 9 : le scan A les distingue bien, B et C les confondent
                if second and margin < 1.4 and second[4] == c and re.sub("[39]", "#", second[5]) == re.sub("[39]", "#", v):
                    # « 3 » lu tel quel par un OCR fait foi : 3 est souvent lu 9 (ou g), jamais l'inverse
                    reads = [(it["ref"]["ch"] + "," + re.sub(r"\s+", " ", clean_v(it["ref"]["v"])[0])) for k, it in g]
                    z3 = {zz: f"{zz[4]},{zz[5]}" for zz in (scored[0], second)}
                    best = max(z3, key=lambda zz: z3[zz].count("3"))
                    other = scored[0] if best is second else second
                    if any(x == z3[best] for x in reads):
                        s, w, e, b, c, v = best; second = other; margin = 0.5; w = max(w, 1.8); item["fix39"] = True
                ok = w >= 1.75 or (w >= 1.2 and e >= .6 and margin > .25)
                ex = exact.get((b, c, v), set()); dg = re.search(r"9", f"{c}, {v}")
                present = {"CAB"[k] for k, _ in g}
                indep = "A" in ex and bool(ex & {"B", "C"})
                rival = any(len(x) and "A" in x and x & {"B", "C"} for key, x in exact.items() if key != (b, c, v))
                ok = (indep and not rival) or bool(item.get("fix39")) \
                    or (ok and margin > .15 and ("A" not in present) and ex >= {"B", "C"} and not dg) \
                    or (margin > .25 and e >= .6 and w >= 1.5 and bool(ex)) \
                    or ("A" in ex and margin > .25 and w >= 1.4) or (w >= 2.0 and margin > .6) or (w >= 1.35 and e >= .8 and margin > .25) \
                    or (e >= .6 and margin > .25 and w >= .95 and bool(ex) and (ex == {"A"} or not dg) and len(present) == 1)
                item.update(book=b, ch=c, v=v, w=round(w, 2), e=round(e, 2), m=round(margin, 2), sure=bool(ok))
                if second and not ok: item["second"] = f"{second[3]} {second[4]}, {second[5]} ({second[0]:.2f})"
            else:
                item.update(book=g[0][1]["ref"]["book"], ch=None, v=None, sure=False)
            stat["sûr" if item["sure"] else "à vérifier"] += 1
            if not item["sure"]: doubts.append((n, item["slot"], item["col"], item.get("book"), item.get("ch"), item.get("v"), item.get("w"), item.get("e"), item.get("second"), {k: x[:70] for k, x in raws.items()}))
            rec["items"].append(item)
        out.append(rec)
    json.dump(out, open(sys.argv[5], "w"), ensure_ascii=False, indent=0)
    json.dump(doubts, open(sys.argv[5].replace(".json", ".doubts.json"), "w"), ensure_ascii=False, indent=0)
    print(dict(stat))

main()
