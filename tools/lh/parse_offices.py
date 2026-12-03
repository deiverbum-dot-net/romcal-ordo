#!/usr/bin/env python3
"""Étape 2 : lignes annotées -> offices structurés (JSON).

Usage : parse_offices.py <lh.jsonl> <sortie.json>
Le corps des psaumes et des lectures n'est PAS conservé (seulement les références).
"""
import json, re, sys, collections, difflib

VOLS = [(0, 1), (1430, 2), (3410, 3), (5272, 4)]      # première page (index) de chaque tome
RED_MARK = re.compile(r"\{([^{}]*)\}")

pages = [json.loads(l) for l in open(sys.argv[1])]

# --- 1. réparation des espaces parasites devant « ǽ » -----------------------
vocab = collections.Counter()
for p in pages:
    for _, _, sp in p["lines"]:
        for w in re.findall(r"[^\W\d_]+", "".join(s[0] for s in sp)):
            vocab[w.lower()] += 1
def fix_ae(t):
    def f(m):
        a, b = m.group(1), m.group(2)
        return m.group(0) if (len(a) > 2 and vocab[a.lower()] >= 5) or a.lower() in {"et", "in", "ad", "ab", "ex", "ut", "de", "a", "e", "o", "per"} else a + b
    return re.sub(r"([^\W\d_]+) (ǽ)", f, t)

def vol_of(i):
    return max(v for s, v in VOLS if i >= s)
def vol_page(i):
    s, v = max((s, v) for s, v in VOLS if i >= s)
    return i - s + 1

def is_caps_t(t):
    a = [c for c in t if c.isalpha()]
    return len(a) > 5 and sum(c.isupper() for c in a) > 0.85 * len(a)

# --- 2. mise à plat -----------------------------------------------------------
def flat(p):
    out = []
    for x, y, sp in p["lines"]:
        s = [z for z in sp if z[1] != "w"]
        if not s: continue
        size = max(z[2] for z in s)
        if y < 15 and size < 30: continue           # titre courant
        m = "".join("{%s}" % z[0] if z[1] == "r" else z[0] for z in s)
        m = m.replace("}{", "").replace("∫V.", "℣.").replace("∫.", "℟.").replace("∫", "")
        m = re.sub(r"\s+", " ", fix_ae(m)).strip()
        plain = m.replace("{", "").replace("}", "").strip()
        if not plain or plain in ("R", "V"): continue
        bold = any("NewAsteHA" in z[3] or "Bold" in z[3] for z in s)
        ital = all("Italic" in z[3] or "HAIAAP" in z[3] for z in s if z[0].strip())
        blacktxt = "".join(z[0] for z in s if z[1] != "r")
        hasred = any(z[1] == "r" and z[0].strip() for z in s)
        # une rubrique reste une rubrique si son seul texte noir est un renvoi de page
        red = not re.search(r"[^\W\d_]", blacktxt) and hasred
        blk = not hasred
        out.append(dict(x=x, y=y, m=m, t=plain, size=size, small=max(z[2] for z in s if z[0].strip()) < 24,
                        bold=bold, ital=ital, red=red, blk=blk, p=p["p"], side=p["side"]))
    # la référence imprimée à droite d'un label doit suivre ce label
    for i in range(len(out) - 1):
        a, b = out[i], out[i + 1]
        if a["red"] and a["x"] > 200 and abs(a["y"] - b["y"]) < 14 and re.match(r"^\{?(RESPONSORIUM|LECTIO)", b["t"]):
            out[i], out[i + 1] = b, a
    # recoller « Canticum » + référence, et les mots éparpillés d'une même ligne
    res = []
    for l in out:
        pr = res[-1] if res else None
        if pr and abs(pr["y"] - l["y"]) < 10 and (
                (pr["t"] == "Canticum" and l["red"]) or (pr["blk"] and l["blk"] and l["x"] > pr["x"] and not is_caps_t(pr["t"]) and l["size"] > 20)):
            pr["m"] = (pr["m"] + " " + l["m"]).replace("} {", " "); pr["t"] += " " + l["t"]; continue
        mm = re.match(r"^([^{}]{8,}?)\s*\{((?:Cf\. )?(?:[1-4] )?(?:[A-Z][a-z]+\.? )?\d+, ?\d[^{}]*)\}$", l["m"])
        if mm and not l["small"]:          # « Incipit liber Isaiæ {1, 1-18} »
            res.append(dict(l, m=mm.group(1).strip(), t=mm.group(1).strip(), blk=True))
            res.append(dict(l, m="{" + mm.group(2) + "}", t=mm.group(2).strip(), red=True, blk=False, x=600)); continue
        res.append(l)
    return res

lines = [l for p in pages for l in flat(p)]

# --- 3. reconnaissance des titres ---------------------------------------------
MONTHS = "ianuarii februarii martii aprilis maii iunii iulii augusti septembris octobris novembris decembris".split()
HOURS = {
    "ad i vesperas": "vesperae1", "ad ii vesperas": "vesperae2", "ad vesperas": "vesperae",
    "ad invitatorium": "invitatorium", "ad officium lectionis": "lectionis",
    "ad laudes matutinas": "laudes", "ad laudes": "laudes", "ad horam mediam": "media",
    "ad tertiam": "tertia", "ad sextam": "sexta", "ad nonam": "nona", "ad completorium": "completorium",
}
HOUR_RE = re.compile(r"^Ad (I |II )?(Vesperas|Invitatorium|Officium lectionis|Laudes( matutinas)?|Horam mediam|Tertiam|Sextam|Nonam|Completorium)$", re.I)
def hour_key(t):
    """Nom d'heure, tolérant aux coquilles du PDF (« Officlum », « Laude matutinas »...)."""
    t = re.sub(r"[^a-z ]", "", re.sub(r"\s+", " ", t.lower().replace("í", "i"))).strip()
    if t in HOURS: return HOURS[t]
    m = difflib.get_close_matches(t, [h for h in HOURS if len(h) > 12], 1, 0.9)
    return HOURS[m[0]] if m else None
def is_hour(l):
    return not l["red"] and l["blk"] and l["x"] > 40 and len(l["t"]) < 30 and hour_key(l["t"]) is not None
def is_caps(t):
    a = [c for c in t if c.isalpha()]
    return len(a) > 5 and sum(c.isupper() for c in a) > 0.85 * len(a)
DATE_RE = re.compile(r"^(VEL )?(Eodem )?die (\d+|[IVX]+)\s+(%s)" % "|".join(MONTHS), re.I)
DAY_RE = re.compile(r"^(Dominica|Feria|Sabbato|Sabbatum)\b", re.I)
LABELS = {"PSALMODIA", "PRECES", "LECTIO BREVIS", "LECTIO PRIOR", "LECTIO ALTERA", "RESPONSORIUM", "RESPONSORIUM BREVE", "HYMNUS", "LECTIONES", "ORATIO CONCLUSIVA"}
def is_title(l):
    if l["red"] or not l["blk"] or l["small"] or is_hour(l) or l["x"] < 60: return False
    t = l["t"]
    if t in LABELS: return False
    if DATE_RE.match(t) and l["x"] > 200: return True
    if l["bold"] and DAY_RE.match(t): return True
    return is_caps(t)
RANK_RE = re.compile(r"^(Sollemnitas|Festum|Memoria( ad libitum)?|Hebd\. ?[IVX]+ Psalterii|Ad libitum)$", re.I)

# --- 4. découpage en célébrations puis heures ---------------------------------
offices, cur, hour, intitle = [], None, None, False
for l in lines:
    if not l["side"]: continue
    if is_title(l):
        if not intitle:
            cur = dict(vol=vol_of(l["p"]), page=vol_page(l["p"]), side=l["side"][:3], title=[], rank=None, psalter=None, hours=[])
            offices.append(cur); hour = None
        cur["title"].append(l["t"]); intitle = True; continue
    if intitle and l["red"] and RANK_RE.match(l["t"]):
        if "Psalterii" in l["t"]: cur["psalter"] = l["t"]
        else: cur["rank"] = l["t"]
        continue
    if cur is None: continue
    intitle = False
    if is_hour(l):
        hour = dict(hour=hour_key(l["t"]), page=vol_page(l["p"]), lines=[])
        cur["hours"].append(hour); continue
    if hour is None:
        hour = dict(hour="intro", page=vol_page(l["p"]), lines=[]); cur["hours"].append(hour)
    hour["lines"].append(l)

# --- 5. éléments d'une heure ----------------------------------------------------
def unhyph(parts):
    s = ""
    for t in parts:
        if s.endswith("-") and t and t[0].islower(): s = s[:-1] + t
        else: s = (s + " " + t).strip() if s else t
    s = re.sub(r"\s+", " ", s)
    return re.sub(r"\s+([,.;:!?])(?!\.)", r"\1", s.replace(" ;", ";")).strip()
def black(m): return RED_MARK.sub(lambda k: k.group(1) if re.search(r"T\. ?P\.|^\)?\.?$|^\s*\*\s*$|^\s*[–—]+\s*$", k.group(1)) or k.group(1).strip() in ("*", "(", ")", ").", "†") else " ", m)

LAB = {
    "HYMNUS": "hymnus", "PSALMODIA": "psalmodia", "LECTIO PRIOR": "lectioPrior", "LECTIO ALTERA": "lectioAltera",
    "LECTIO BREVIS": "lectioBrevis", "RESPONSORIUM BREVE": "responsoriumBreve", "RESPONSORIUM": "responsorium",
    "PRECES": "preces",
}
def start(l):
    """type d'élément commencé par cette ligne, ou None"""
    t, m = l["t"], l["m"]
    if m.startswith("{"):
        for k, v in LAB.items():
            if t.startswith(k) and (k != "RESPONSORIUM" or not t.startswith("RESPONSORIUM BREVE")):
                return v
        if re.match(r"^\{\s*Ant\. ?\d?", m): return "ant"
        if re.match(r"^Antiphona \d$", t.strip()): return "ant"
        if re.match(r"^\{Ad (Benedictus|Magnificat|Nunc dimittis),? ", m): return "antEv"
        if re.match(r"^\{Oratio\s*\}?$", m) : return "oratio"
        if l["red"] and re.match(r"^(Psalmus \d|Canticum (cf\. )?([1-4] )?[A-Z][a-z]+,? \d|Canticum \d)", t, re.I) and l["x"] > 40: return "psalmus"
        if m.startswith("{℣"): return "v"
        if m.startswith("{℟"): return "r"
        if l["red"] and re.match(r"^[IVX]+$", t) and l["x"] > 300: return "div"
        if re.match(r"^\{.*, ant\. ?\}", m) : return "antRub"
    if t.startswith("Ad Nunc dimittis"): return "antEv"
    if t == "LECTIO": return "lectioAltera"                      # commémorations de Carême / 17-31 déc.
    if re.match(r"^L[eé]ctio sancti Evang", t): return "evangelium"
    if re.match(r"^\{?Canticum [IVX]+\b", m) and "{" in m: return "psalmus"
    return None
REF_RE = re.compile(r"^(Cf\. )?([1-4] )?([A-Z][a-z]+\.? )?\d+, ?\d|^(Cf\. )?([1-4] )?[A-Z][a-z]+ \d+")

COND = re.compile(r"^(Pro |Vel |Tempore |Extra |Alia|Aliæ|In )[^.]*:$|^Vel alia")
LEC = re.compile(r"^(De (libro|libris|Ep[ií]st[uo]la|Áctibus|Actibus|Cántico)|Incipit (liber|Epistula)|Léctio libri)")
DIAG = collections.Counter()
def elements(ls):
    els, e, year, last = [], None, None, None
    for l in ls:
        k = start(l)
        # variante d'une lecture (« Pro presbytero : ») sans nouveau titre LECTIO
        if not k and e and e["k"] == "responsorium" and last and (l["red"] and COND.match(l["t"]) or not l["red"] and LEC.match(l["t"])):
            e = dict(k=last, L=[dict(l, t="(variante)", m="", red=False), l], vp=vol_page(l["p"]), var=1); els.append(e); continue
        if k in ("lectioPrior", "lectioAltera"): last = k
        my = re.match(r"^Anno \{?([ABC])\}?\.?$", l["m"]) or re.match(r"^\{Anno ([ABC])\.?\}$", l["m"])
        if my and e:
            e["L"].append(dict(l, year=my.group(1))); continue
        if k in ("v", "r") and e and e["k"] in ("responsorium", "responsoriumBreve"):
            e["L"].append(l); continue
        if k == "r" and e and e["k"] == "versus":
            e["L"].append(l); continue
        if k in ("v", "r"): k = "versus"
        # antiennes au choix ou selon le temps (« Vel: », « Tempore paschali: ») : une entrée par antienne
        mh = re.match(r"^\{\s*((?:Vel|Pro (?!psalm)|Tempore|Feria|Sabbato|Dom\.|Dominica|Die \d|In (?:Nativ|festo|Epiph|Baptis|sollemn))[^}]{0,70}?):\s*\}", l["m"])
        if not k and e and e["k"] in ("ant", "antEv") and mh and not my:
            b = e.get("base") or dict(L0=e["L"][0], multi=e.get("multi"))
            e = dict(k=e["k"], L=[l], vp=vol_page(l["p"]), base=b, multi=b.get("multi") or (int(x.group(1)) if (x := re.search(r"Ant\. ?(\d)", b["L0"]["m"])) else None), cond=mh.group(1).strip(), split=1, pos=len(els)); els.append(e); continue
        if not k and e and mh and e["k"] in ("hymnus", "responsoriumBreve", "lectioBrevis"):
            lab = {"hymnus": "HYMNUS", "responsoriumBreve": "RESPONSORIUM BREVE", "lectioBrevis": "LECTIO BREVIS"}[e["k"]]
            head = dict(l, t=lab, m="{%s}" % lab, red=True)
            rest = l["m"][mh.end():]
            L = [head] + ([dict(l, m=rest, t=re.sub(r"[{}]", "", rest).strip(), red=False, blk=True)] if rest.strip() else [])
            e = dict(k=e["k"], L=L, vp=vol_page(l["p"]), base=e.get("base") or dict(L0=e["L"][0]), cond=mh.group(1).strip()); els.append(e); continue
        if k == "antRub" and e and e["k"] == "antEv" : e["L"].append(l); continue
        if k:
            e = dict(k=k, L=[l], vp=vol_page(l["p"])); els.append(e)
            if k == "ant" and l["t"].startswith("Antiphona "): e["multi"] = int(l["t"].split()[1])
            continue
        if l["red"] and not REF_RE.match(l["t"]) and not (e and e["k"] in ("lectioPrior", "lectioAltera", "lectioBrevis", "responsorium", "psalmus", "oratio", "antEv", "preces", "ant", "hymnus", "div")):
            if e and e["k"] == "rubrica": e["L"].append(l)
            else:
                e = dict(k="rubrica", L=[l], vp=vol_page(l["p"])); els.append(e)
            continue
        if e is None:
            e = dict(k="rubrica", L=[l], vp=vol_page(l["p"])); els.append(e); continue
        e["L"].append(l)
    # un titre seul, aussitôt suivi de variantes, n'est pas un élément
    out = []
    for q, e in enumerate(els):
        nx = els[q + 1] if q + 1 < len(els) else None
        if nx and nx["k"] == e["k"] and nx.get("base") and not e.get("base") and e["k"] in ("hymnus", "responsoriumBreve", "lectioBrevis", "ant", "antEv"):
            if not any(x.get("blk") for x in e["L"][1:]) and not re.sub(r"[\W\d_]", "", re.sub(r"\{[^}]*\}|^(HYMNUS|RESPONSORIUM BREVE|LECTIO BREVIS)", "", e["L"][0]["m"])): continue
        # « Pro papa: » au milieu d'un hymne : strophe de rechange, pas un autre hymne (l'hymne finit par « Amen »)
        pv = out[-1] if out else None
        if e["k"] == "hymnus" and e.get("base") and pv and pv["k"] == "hymnus":
            bl = [x for x in pv["L"][1:] if x.get("blk")]
            if len(bl) > 3 and not any(re.search(r"Amen\.?", x["t"]) for x in bl):
                pv["L"] += [dict(x, cond_head=e["cond"]) if i == 0 else x for i, x in enumerate(e["L"])]; continue
        out.append(e)
    return out
def stanzas(L):
    """Strophes : séparées par un blanc vertical ; « when » = strophe réservée (« Pro papa »)."""
    res, py, pp, when, sep = [], None, None, None, True
    for l in L:
        if l.get("cond_head"): when = l["cond_head"]; sep = True; continue
        if not l.get("blk") or l["red"]: continue
        t = re.sub(r"\s+", " ", l["t"]).strip()
        if not t: continue
        new = sep or (pp == l["p"] and l["y"] - py > 44)
        if new:
            if res and not sep: when = None
            res.append(dict(lines=[t], **({"when": when} if when else {})))
        else: res[-1]["lines"].append(t)
        sep = False; py, pp = l["y"], l["p"]
    return res
def paragraphs(L):
    res = []
    for l in L:
        if l["red"] or not l.get("blk"): continue
        t = black(l["m"]).strip()
        if not t: continue
        if not res or l["x"] > 95 and l["x"] < 160 and len(res[-1]) and re.search(r"[.!?»:]\W*$", res[-1][-1]): res.append([t])
        else: res[-1].append(t)
    return [unhyph(r) for r in res]

VERSE = re.compile(r"\{\s*(\d+) ?([a-e])?\s*\}")
def by_year(L, first_strip=None):
    out, y, buf = {}, "*", []
    for l in L:
        if "year" in l:
            out[y] = buf; y, buf = l["year"], []; continue
        buf.append(l)
    out[y] = buf
    return {k: v for k, v in out.items() if v}

def proc(e):
    L, k = e["L"], e["k"]
    o = dict(k=k, p=e["vp"])
    if e.get("var"): o["alt"] = True
    if e.get("cond") and k in ("hymnus", "responsoriumBreve", "lectioBrevis"): o["cond"] = e["cond"]; o["split"] = 1
    if k == "evangelium":
        o["intro"] = L[0]["t"]; r = next((x["t"] for x in L[:7] if x["red"] and re.match(r"^((Mt|Mc|Lc|Io) )?\d+, ?\d", x["t"])), None)
        o["intro"] = " ".join(x["t"] for x in L[:3] if not x["red"])
        m = re.search(r"(\d+, ?[\d\-. a-k—;,]+)$", L[0]["t"]); o["ref"] = r or (m and m.group(1)); return o
    if k in ("ant", "antEv", "antRub"):
        m0 = L[0]["m"]
        mm = re.match(r"^\{([^}]*)\}(.*)$", m0)
        head = (mm.group(1) if mm else m0).strip()
        o["label"] = head
        n = re.search(r"Ant\. ?(\d)", head)
        if n: o["n"] = int(n.group(1))
        if e.get("multi"): o["n"] = e["multi"]
        mp = re.search(r"ant(?:iphona|\.)?,? ((?:pro|Pro) [^:}]+)", head)
        if mp and not e.get("cond"): o["cond"] = mp.group(1).strip().rstrip(".")
        if e.get("cond"): o["cond"] = e["cond"]; o["label"] = e["base"]["L0"]["t"] if e.get("base") else head; o["split"] = 1
        txt = {}
        rest = dict(L[0], m=(mm.group(2) if mm else ""))
        for y, ls in by_year([rest] + L[1:]).items():
            body, rub = [], []
            for l in ls:
                (rub if l.get("red") and l is not rest else body).append(l)
            s = unhyph([black(l["m"]).strip() for l in body if black(l["m"]).strip()])
            if s: txt[y] = s
            if rub: o.setdefault("rub", []).append(unhyph([l["t"] for l in rub]))
        o["text"] = txt.get("*") if set(txt) <= {"*"} else txt
    elif k == "hymnus":
        o["label"] = L[0]["t"]
        o["pages"] = [int(x) for x in re.findall(r"\b(\d{2,4})\b", L[0]["t"] + " " + " ".join(l["t"] for l in L[1:3] if l["red"]))]
        b = [l for l in L[1:] if l["blk"]]
        o["stanzas"] = stanzas(L[1:])
        o["incipit"] = b[0]["t"] if b else (re.sub(r"^HYMNUS,?\s*", "", L[0]["t"]) or None)
    elif k == "psalmus":
        o["ref"] = L[0]["t"]
        vs = []
        for l in L[1:]:
            vs += [a + (b or "") for a, b in VERSE.findall(l["m"])]
        if vs: o["first"], o["last"] = vs[0], vs[-1]
        o["title"] = unhyph([l["t"] for l in L[1:4] if l["red"] and not re.match(r"^\d+$", l["t"])]) or None
        if any("Psalmus" in l["t"] for l in L[1:]): o["flag"] = 1
    elif k in ("lectioPrior", "lectioAltera", "lectioBrevis"):
        o["label"] = L[0]["t"]
        if L[0]["t"] == "LECTIO": o["cond"] = "Pro commemoratione"
        redl = [l["t"] for l in L[1:8] if l["red"] and not re.match(r"^\d+$", l["t"])]
        intro = []
        for l in L[1:6]:
            if l["red"] and COND.match(l["t"]):
                o["cond"] = l["t"].rstrip(":"); continue
            if l["red"]: break
            if l["blk"] and not l["m"].startswith("{"): intro.append(l["t"])
        if k != "lectioBrevis": o["intro"] = unhyph(intro)
        o["red"] = redl
        vs = [a for l in L[1:] for a, b in VERSE.findall(l["m"])]
        if vs: o["verses"] = [int(v) for v in vs]
        body = [l for l in L[1:] if not l["red"]]
        if k == "lectioAltera": o["body"] = paragraphs(L[1:])
        if body: o["incipit"] = " ".join(unhyph([black(l["m"]).strip() for l in body[len(intro) if k != "lectioBrevis" else 0:][:2]]).split()[:8])
    elif k in ("responsorium", "responsoriumBreve", "versus"):
        refs = [l["t"] for l in L if l["red"] and not re.match(r"^RESPONSORIUM", l["t"])]
        o["label"] = L[0]["t"] if k != "versus" else None
        mr = re.match(r"^RESPONSORIUM(?: BREVE\b)?\s*(\S.*)$", L[0]["t"]) if k != "versus" else None
        if mr: refs = [mr.group(1)] + refs
        o["ref"] = refs
        s = unhyph([l["m"].replace("{", "").replace("}", "") for l in L if not (l["red"])])
        o["text"] = s
    elif k in ("preces", "oratio"):
        o["parts"] = []
        for l in L[1:]:
            o["parts"].append([l["x"], "r" if l["red"] else "k", l["m"].replace("{", "").replace("}", "") if not l["red"] else l["t"], 1 if l["ital"] else 0])
        if k == "preces" and L[0]["t"] != "PRECES": o["label"] = L[0]["t"]
    elif k == "div":
        o["n"] = L[0]["t"]
        vs = [a + (b or "") for l in L[1:] for a, b in VERSE.findall(l["m"])]
        if vs: o["first"], o["last"] = vs[0], vs[-1]
        else: o["body"] = unhyph([black(l["m"]).strip() for l in L[1:] if not l["red"]])
    else:
        o["text"] = unhyph([l["t"] for l in L])
    return o

for off in offices:
    for h in off["hours"]:
        h["els"] = [proc(e) for e in elements(h.pop("lines"))]
json.dump(offices, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
print(len(offices), "offices")

if "--diag" in sys.argv:
    for a, n in DIAG.most_common(): print(n, a)
