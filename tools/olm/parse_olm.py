#!/usr/bin/env python3
"""Étape 2 (OLM) : lignes -> formulaires numérotés, pour UN OCR.
Usage : parse_olm.py <pages.json> <première page du n. 1> <sortie.json>
"""
import sys, re, json, difflib

BOOKS = """Gen Ex Lev Num Deut Ios Iudc Ruth|1 Sam|2 Sam|1 Reg|2 Reg|1 Par|2 Par|Esd Neh Tob Iudt Est|1 Mac|2 Mac|Iob Ps Prov Eccle Cant Sap Sir Is Ier Lam Bar Ez Dan Os Ioel Am Abd Ion Mich Nah Hab Soph Agg Zach Mal
Mt Mc Lc Io Act Rom|1 Cor|2 Cor|Gal Eph Phil Col|1 Thess|2 Thess|1 Tim|2 Tim|Tit Philem Hebr Iac|1 Petr|2 Petr|1 Io|2 Io|3 Io|Iudae Ap"""
BK = []
for part in BOOKS.replace("\n", " ").split("|"):
    part = part.strip()
    BK += [part] if re.match(r"\d ", part) else part.split()
NUMBERED = {b[2:] for b in BK if b[0].isdigit()}
VARIANTS = {  # lectures OCR fréquentes -> sigle
    "Me": "Mc", "Le": "Lc", "Lo": "Lc", "Loc": "Lc", "Lec": "Lc", "To": "Io", "lo": "Io", "Jo": "Io", "Ilo": "Io", "ls": "Is", "1s": "Is", "Js": "Is", "ler": "Ier", "Ter": "Ier", "Jer": "Ier",
    "lob": "Iob", "Job": "Iob", "loel": "Ioel", "Joel": "Ioel", "lon": "Ion", "Jon": "Ion", "los": "Ios", "Jos": "Ios", "lac": "Iac", "Jac": "Iac", "Tac": "Iac", "ludc": "Iudc", "Iudic": "Iudc", "ludt": "Iudt", "Iudith": "Iudt", "Iudit": "Iudt", "Iud": "Iudae", "ludae": "Iudae", "Judae": "Iudae",
    "Heb": "Hebr", "Hcbr": "Hebr", "Phlm": "Philem", "Philm": "Philem", "Apoc": "Ap", "Petri": "Petr", "Pt": "Petr", "Ez.": "Ez", "Os.": "Os", "Eccli": "Sir", "Lue": "Lc", "Dcut": "Deut", "Dt": "Deut", "Mch": "Mich", "Mic": "Mich", "Sof": "Soph", "Zac": "Zach", "Tb": "Tob", "Mach": "Mac", "Thes": "Thess", "Prv": "Prov", "Qo": "Eccle", "Eccl": "Eccle", "Esdr": "Esd", "Exod": "Ex", "Mr": "Mt", "M t": "Mt", "Acr": "Act", "AcT": "Act", "Ag": "Agg", "Aggae": "Agg", "Ioan": "Io", "PsS": "Ps", "Pss": "Ps", "Hcb": "Hebr", "Rcm": "Rom", "Gcn": "Gen", "Rcg": "Reg", "Ncm": "Num", "Act.": "Act", "Eph.": "Eph", "Iv": "Lv", "Lv": "Lev", "Epb": "Eph", "Epbh": "Eph", "Gol": "Col", "Goll": "Col", "Car": "Cor", "Gor": "Cor", "Cer": "Cor", "Cot": "Cor", "lIo": "Io", "Cani": "Cant", "Cont": "Cant", "Ex.": "Ex", "Iér": "Ier", "Fz": "Ez", "Th": "Thess", "Phm": "Philem", "Pbm": "Philem", "Phin": "Philem", "Tb.": "Thess", "Idt": "Iudt", "Idc": "Iudc",
}
SIGLES = {b.split()[-1] for b in BK} | set(VARIANTS)
ABBR = sorted(SIGLES, key=len, reverse=True)
D = r"[0-9IlioOrgszSZ:JT\]\[!íÍtxL]"
REF = re.compile(
    r"(?P<cf>[CG]f\.? ?)?(?P<n>[1-3IilrJ\]]|[aqg]) ?\.? ?(?P<nb>%s)\.? ?(?P<nr>%s{1,3})[,.:] ?(?P<nt>[^«:(]*)" % ("|".join(sorted(map(re.escape, NUMBERED | {k for k, v in VARIANTS.items() if v in NUMBERED}), key=len, reverse=True)), D)
    + r"|(?P<cf2>[CG]f\.? ?)?(?P<b>%s)\.? ?(?P<r>%s{1,3})(?P<sep>[,.:] ?| —|-)(?P<t>[^«:(]*)" % ("|".join(map(re.escape, ABBR)), D))

def digits(s):
    for a, b in (("I", "1"), ("l", "1"), ("i", "1"), ("r", "1"), (":", "1"), ("J", "1"), ("]", "1"), ("!", "1"), ("í", "1"), ("Í", "1"), ("o", "0"), ("O", "0"), ("s", "5"), ("S", "5"), ("z", "2"), ("Z", "2"), ("T", "1"), ("t", "1"), ("[", "1"), ("x", "1"), ("L", "1"),("g","9")):
        s = s.replace(a, b)
    return s

def norm_verses(t):
    """Normalise la partie versets ; renvoie (texte normalisé, douteux?)"""
    t = t.strip().rstrip(".,;:« ").replace("—", "–").replace("--", "–").replace("·", ".").replace("•", ".")
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(?<![\d]):[rilI1]?(?=[\-.\d a-k]|$)", "1", t); t = re.sub(r"1:[irl]?(?=-)", "1", t)
    t = re.sub(r"(?<=[\dIlioOrsg]) (?=[\dIlioOrsg]{1,2}(?:[a-k]{0,3})(?:[\-.,;: ]|$))(?!et|vel)", "", t)
    t = re.sub(r"[oO](?=\d)|(?<=\d)[oO]", "0", t)
    doubt = False
    out = []
    for tok in re.split(r"([,.;\-–() ]+)", t):
        if not tok or re.match(r"[,.;\-–() ]+$", tok): out.append(tok); continue
        if tok in ("et", "vel", "usque", "ad", "gr", "n", "nn", "cf", "Cf"): out.append(tok); continue
        m = re.match(r"^([0-9IlioOrsSzZgJTt\]!:íx]{1,3}?)([a-f]{0,5}|[h-k])$", tok) if not re.match(r"^\d+[a-k]{1,2}$", tok) or re.search("g", tok) else re.match(r"^(\d+)([a-k]*)$", tok)
        if m:
            d, l = m.group(1), m.group(2)
            if not re.match(r"^\d+$", d): doubt = True
            out.append(digits(d) + l)
        else: out.append(tok); doubt = True
    s = "".join(out)
    s = re.sub(r"\s*([,.;])\s*", r"\1 ", s); s = re.sub(r"\s*-\s*", "-", s); s = re.sub(r"\s*–\s*", "–", s)
    return s.strip().rstrip(".,;"), doubt

def parse_ref(txt):
    """Première référence biblique trouvée en DÉBUT de txt."""
    t = txt.strip()
    t = re.sub(r"(?<=[\s,])[:]+[rilI1:]{0,2}(?=[-.\d])", "1", t)          # « :r-9 » = « 1-9 »
    t = re.sub(r"(?<=[\s\d])1:[irl1:]?(?=-)", "1", t)
    t = re.sub(r"(?<=[-.\s])1:(?=\d)", "1", t)
    m = REF.match(t)
    if not m: return None
    if m["nb"] and VARIANTS.get(m["nb"], m["nb"]) == "Io" and re.match(r"^\S{1,2}\. ", t):
        return None            # « 2. Io 6, 39 » : élément 2 d'une liste, pas 2 Io
    if m["nb"]:
        b = VARIANTS.get(m["nb"], m["nb"]); n = digits(m["n"]) if m["n"] not in ("a", "q", "g") else "2"
        if b not in NUMBERED or f"{n} {b}" not in BK: return None
        book, ch, rest, cf = f"{n} {b}", m["nr"], m["nt"], m["cf"]
    else:
        book = VARIANTS.get(m["b"], m["b"]); ch, rest, cf = m["r"], m["t"], m["cf2"]
        if book not in BK: return None
    ch = digits(ch)
    if not ch.isdigit(): return None
    v, doubt = norm_verses(rest)
    return dict(book=book, ch=ch, v=v, cf=bool(cf), doubt=doubt, len=m.end())

def label(words):
    """Étiquette de champ en tête de ligne : (slot, nb de mots consommés)"""
    ws = [w[2] for w in words]
    if not ws: return None
    w0 = re.sub(r"[^A-Za-z]", "", ws[0]).lower()
    x0 = words[0][0]
    def sim(a, b): return difflib.SequenceMatcher(None, a, b).ratio()
    if w0.startswith(("psalm", "ps")) and len(ws) > 1 and (sim(re.sub(r"[^a-z]", "", ws[1].lower()), "resp") > 0.6 or sim(re.sub("[^a-z]", "", ws[1].lower()), "responsorius") > .7): return ("PS", 2)
    if sim(w0, "alleluia") > 0.75 and (ws[0].isupper() or len(ws) > 1 and x0 < 0.3) : return ("AL", 1)
    if sim(w0, "evang") > 0.65 or sim(w0, "evangelium") > 0.75 or sim(w0, "evangelia") > 0.75:
        return ("EV", 1)
    j = " ".join(ws[:4]).lower()
    if re.search(r"^.{0,3} ?(a[nw][tiw]e|awte|ante|anre) ?ev", j) or re.match(r"^\W*[yvw]?\W* ?(v|y|w)?\W*antee?v", j.replace(" ", "")):
        k = next((i for i, w in enumerate(ws) if re.match(r"(?i)ev", w)), 1)
        return ("AL", k + 1)
    if re.match(r"(?i)^l.{0,3}[cgr].{0,3}[io0]", ws[0]) and sim(re.sub(r"[^a-z]", "", ws[0].lower().replace("1", "i").replace("0", "o")), "lectio") > 0.5 and (ws[0][1:3].isupper() or ws[0] != "Lectio" or True):
        if len(ws) > 1 and re.match(r"^[I1l|JÍ!]{2}\.?$", ws[1]): return ("L2", 2)
        if len(ws) > 1 and re.match(r"^[I1lJ|Í!:]\.?$", ws[1]): return ("L1", 2)
        if len(ws) > 1 and re.match(r"^O?[I1l|OÍ]{1,3}$", ws[1]): return ("L2" if len(ws[1].strip("O")) > 1 else "L1", 2)
        if len(ws) > 2 and ws[1] in ("|", "—", "-") : return ("L1", 1)
        if len(ws) == 1 or words[1][0] > 0.17 and len(ws[0]) > 5: return ("L?", 1)
    return None

def main():
    pages = json.load(open(sys.argv[1])); start = int(sys.argv[2])
    # passe 2 : numéros attendus par page (vus par les autres OCR), {page: [n, ...]}
    expect = {int(k): v for k, v in json.load(open(sys.argv[4])).items()} if len(sys.argv) > 4 and sys.argv[4] != "-" else None
    TWO = set(json.load(open(sys.argv[6]))) if len(sys.argv) > 6 else set()
    align = {int(k): v for k, v in json.load(open(sys.argv[5])).items()} if len(sys.argv) > 5 else {}
    recs, cur, last, slot, two = [], None, 0, None, False
    for pi in range(start - 1, len(pages)):
        P = pages[pi]
        if last >= 1025 and pi: break
        for li, (y, words) in enumerate(P):
            if li == 0 and y < 0.10 and (any(re.match(r"^\d{1,3}$", w[2]) for w in words) or " ".join(w[2] for w in words).upper() == " ".join(w[2] for w in words)): continue
            # tirets/points parasites en tête
            while words and re.match(r"^[\W_]+$", words[0][2]) and words[0][2] not in ("«",) and len(words) > 1 and words[0][2] not in ("(",): words = words[1:]
            if not words: continue
            t0 = words[0][2].strip(".,;|")
            mnum = re.match(r"^(\d{1,4})$", t0)
            fz = None
            if expect is not None:
                todo = [e for e in expect.get(align.get(pi + 1, pi + 1), []) if e > last]
                cand = digits(t0.replace("\u00b7", ""))
                g0 = (words[1][0] - words[0][1]) if len(words) > 1 else 1
                if todo and re.match(r"^[\w:!]{1,4}$", t0) and cand.isdigit() and words[0][0] < 0.40 and (g0 > 0.03 or len(words) == 1):
                    fz = next((e for e in todo if cand == str(e)), None)
                    es = str(todo[0])
                    if fz is None and not (last < int(cand) <= last + 8) and len(es) == len(cand) >= 2 and sum(a != b for a, b in zip(es, cand)) == 1:
                        fz = todo[0]
                mnum = re.match(r".*", t0) if fz else None
            if mnum:
                n = fz or int(mnum.group(1))
                bis = words[1][2].strip(".") if len(words) > 1 and words[1][2] in ("bis", "ter", "quater") else ""
                nxt = words[len(bis) and 2 or 1] if len(words) > (2 if bis else 1) else None
                gap = (nxt[0] - words[0][1]) if nxt else 1
                ok = fz is not None or last < n <= last + 4 and (gap > 0.025 or nxt is None) and not (nxt and re.match(r"^[,.]", nxt[2])) and not (nxt and n == 1 and nxt[2] in {"Cor", "Reg", "Sam"})
                # dans les listes numérotées (communs), un petit indice n'est jamais le n. suivant car n >= 700
                if ok:
                    cur = dict(n=n, page=pi + 1, pageC=align.get(pi + 1, pi + 1), head=" ".join(w[2] for w in words[1:]), items=[], two=False)
                    recs.append(cur); last = n; slot = None; two = False
                    h = cur["head"].lower()
                    if re.search(r"ann.{0,3}\W", h) and len(re.findall(r"(?i)an+[nwo]*o?\b", h)) >= 1 and 305 <= n <= 510 or n in TWO: two = True; cur["two"] = True
                    lab = None
                    ws2 = words[1:]
                    continue
            if cur is None: continue
            lab = label(words)
            if lab:
                slot = lab[0]; words = words[lab[1]:]
                if slot == "EV" or slot == "AL": pass
                if not words: 
                    cur["items"].append(dict(slot=slot, mark=True)); continue
            # colonnes
            segs = [("", words)]
            if two and slot not in ("AL", "EV", None):
                L = [w for w in words if w[0] < 0.475]; R = [w for w in words if w[0] >= 0.475]
                segs = [(c, s) for c, s in (("I", L), ("II", R)) if s]
            for col, ws in segs:
                while ws and re.match(r"^[\W_]+$", ws[0][2]): ws = ws[1:]
                if not ws: continue
                t = " ".join(w[2] for w in ws)
                pre, tt = "", t
                mm = re.match(r"^((?:[ABC]{1,3}|vel|Vel|[ivx]+\)|[IVXlJ1-9r][0-9IVXlr]{0,2}[.,]|[g]\.|\d{1,2}[.,]|[ABC] ?[.:]))[:.]? +", tt)
                ref = parse_ref(tt)
                if not ref and mm:
                    r2 = parse_ref(tt[mm.end():])
                    if r2: pre, tt, ref = mm.group(1), tt[mm.end():], r2
                if not ref:
                    mm2 = re.match(r"^\(?([ABC])\)? +", tt)
                x0 = ws[0][0]
                if ref:
                    cur["items"].append(dict(slot=slot, col=col, pre=pre, ref=ref, x=x0, raw=t))
                else:
                    it = next((i for i in reversed(cur["items"]) if i.get("col", "") == col or not col), None)
                    if it is not None and not it.get("mark"):
                        it["raw"] += " ¶" + t
                    elif slot is None: cur["head"] += " ¶" + t
                    else: cur["items"].append(dict(slot=slot, col=col, pre="", ref=None, x=x0, raw=t))
    json.dump(recs, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
    print(len(recs), "formulaires ; dernier n.", last, "; manquants :", sorted(set(range(1, last + 1)) - {r["n"] for r in recs})[:60])

if __name__ == "__main__": main()
