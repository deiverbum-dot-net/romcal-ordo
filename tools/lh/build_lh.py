#!/usr/bin/env python3
"""Étape 3 (LH) : offices.json -> hours.json (références seules) et hours.texts.json (avec textes)
Usage : build_lh.py <offices.json> <hours.json> <hours.texts.json>
Même clé d'office et même heure dans les deux fichiers ; même ordre aussi, si l'on saute les rubriques (présentes
seulement dans les textes). Les identifiants sont en latin.
"""
import sys, re, json, unicodedata, collections
O = json.load(open(sys.argv[1]))
ROM = {r: i for i, r in enumerate("0 I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII XXIV XXV XXVI XXVII XXVIII XXIX XXX XXXI XXXII XXXIII XXXIV".split())}
DAY = {"dominica": 0, "feria ii": 1, "feria secunda": 1, "feria iii": 2, "feria tertia": 2, "feria iv": 3, "feria quarta": 3, "feria v": 4, "feria quinta": 4, "feria vi": 5, "feria sexta": 5, "sabbato": 6}
MON = {m: i + 1 for i, m in enumerate("ianuarii februarii martii aprilis maii iunii iulii augusti septembris octobris novembris decembris".split())}
def na(s):
    s = re.sub(r"[ǽǼ]", "ae", s).replace("æ", "ae").replace("Æ", "AE").replace("œ", "oe").replace("Œ", "OE")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
def day(t):
    t = na(t).lower()
    for k in sorted(DAY, key=len, reverse=True):
        if t.startswith(k): return DAY[k]
# --- clé de chaque office -----------------------------------------------------------------
FIXED = {70: "season/1/advent-1", 92: "season/1/advent-2", 108: "season/1/christmas-1", 126: "season/1/christmas-2", 109: "christmas/day", 110: "christmas/holy-family",
         111: "christmas/12-26", 112: "christmas/12-27", 113: "christmas/12-28", 118: "christmas/01-01", 119: "christmas/sunday-2", 128: "epiphany/0", 135: "epiphany/baptism",
         300: "season/2/lent-1", 340: "season/2/lent-2", 346: "triduum/thu", 347: "triduum/fri", 348: "triduum/sat", 349: "easter/1/0", 350: "season/2/easter-1", 357: "easter/2/0",
         390: "easter/ascension", 391: "season/2/easter-2", 401: "easter/pentecost", 712: "ot/trinity", 713: "ot/corpus-christi", 714: "ot/sacred-heart", 811: "saints/3/immaculate-heart", 1047: "ot/34/0", 859: "common/3/mary-saturday", 1195: "common/4/mary-saturday"}
COMMON = [("DEDICATIONIS ECCL", "dedication"), ("COMMUNE BEAT", "mary"), ("COMMUNE APOST", "apostles"), ("COMMUNE MARTYRUM", "martyrs"), ("PRO UNO MARTYRE", "martyr"), ("COMMUNE PASTORUM", "pastors"),
          ("COMMUNE DOCTORUM", "doctors"), ("COMMUNE VIRGINUM", "virgins"), ("SANCTORUM VIRORUM", "holy-men"), ("SANCTARUM MULIERUM", "holy-women"), ("PRO RELIGIOSIS", "religious"),
          ("PRO IIS QUI OPERA", "works-of-mercy"), ("PRO EDUCATORIBUS", "educators"), ("OFFICIUM DEFUNCTORUM", "dead")]
def key_of(i, x, st):
    if i in FIXED: return FIXED[i]
    v, t, s = x["vol"], " ".join(x["title"]), x["side"]; T = na(t); U = T.upper()
    sd = " ".join(s)
    if s and s[0] == "Completorium":
        if "I VESPERAS" in U and "II VESPERAS" not in U: return f"compline/{v}/saturday"
        if "II VESPERAS" in U: return f"compline/{v}/sunday"
        d = day(t)
        return f"compline/{v}/{['sunday','monday','tuesday','wednesday','thursday','friday','saturday'][d]}" if d is not None else None
    if "PSALMODIA COMPLEMENTARIS" in U: return f"psalter/{v}/complementary"
    if not any(h["hour"] != "intro" for h in x["hours"]) and not re.match(r"(?i)(eodem )?die \d", T): return None
    for k, n in COMMON:
        if k in U and x["page"] > 900: return f"common/{v}/{n}"
    m = re.search(r"Hebd ([IVX]+)", sd)
    if x["page"] > 1700: return None
    if "Propr" in (s[0] if s else "") or re.match(r"(?i)(eodem )?die \d+ \w+", T) and x["page"] > 900:
        m = re.match(r"(?i)(?:eodem )?die (\d+) (\w+)", T) or re.search(r"(?i)die (\d+) (\w+)", na(sd))
        if not m or m[2].lower() not in MON: return None
        return f"saints/{v}/{MON[m[2].lower()]:02d}-{int(m[1]):02d}"
    if s and (s[0] == "Psalterium" or v < 3 and re.search(r"HEBDOMADAE [IV]+$", U) or re.match(r"(HEBDOMADA [IV]+ )?DOMINICA$", U)):
        w = ROM[m[1]] if m else st["w"]; st["w"] = w
        return f"psalter/{v}/{w}/{day(T.replace('HEBDOMADA '+(m[1] if m else '')+' ', '') if T.startswith('HEBDOMADA') else t)}"
    if v == 1:
        mm = re.match(r"(?i)die (\d+) decembris", T)
        if mm and x["page"] < 900: return f"advent/12-{int(mm[1]):02d}" if int(mm[1]) < 25 else f"christmas/12-{int(mm[1])}"
        mm = re.match(r"DIE (\d+) IANUARII VEL", U)
        if mm: return f"epiphany/{int(mm[1]) - 6}"
        mm = re.match(r"DIE (\d+) IANUARII", U)
        if mm: return f"christmas/01-{int(mm[1]):02d}"
        if m: return f"advent/{ROM[m[1]]}/{day(T)}"
    if v == 2 and x["page"] < 850:
        if "cineres" in sd or "Cinerum" in sd: return f"lent/0/{day(T)}"
        if "Octavam" in sd: return f"easter/1/{day(T)}"
        if "Hebd Sancta" in sd: return f"lent/6/{day(T)}"
        if m: return f"{'lent' if x['page'] < 330 else 'easter'}/{ROM[m[1]]}/{day(T)}"
    if v >= 3:
        mm = re.match(r"DOMINICA ([IVX]+) PER", U)
        if mm: return f"ot/{ROM[mm[1]]}/0"
        if U.startswith("HEBDOMADA XXXIV"): return "ot/34/week"
        if m and day(T) is not None: return f"ot/{ROM[m[1]]}/{day(T)}"
    return None
# --- livres bibliques -----------------------------------------------------------------------
BK = [("isai", "Is"), ("exod", "Ex"), ("apocalyps", "Ap"), ("ieremi", "Ier"), ("hebr", "Hebr"), ("deuteron", "Deut"), ("iob", "Iob"), ("ezechiel", "Ez"), ("ecclesiastico", "Sir"), ("ecclesiasticus", "Sir"), ("ecclesiastes", "Eccle"),
      ("sapienti", "Sap"), ("iudicum", "Iudc"), ("zachari", "Zach"), ("ephesi", "Eph"), ("galat", "Gal"), ("proverb", "Prov"), ("philippens", "Phil"), ("danie", "Dan"), ("colossens", "Col"), ("roman", "Rom"), ("iosue", "Ios"),
      ("mich", "Mich"), ("numeri", "Num"), ("actibus", "Act"), ("actuum", "Act"), ("osee", "Os"), ("esther", "Est"), ("levitic", "Lev"), ("amos", "Am"), ("cantico cant", "Cant"), ("lamentation", "Lam"), ("baruch", "Bar"), ("ioel", "Ioel"),
      ("sophoni", "Soph"), ("habacuc", "Hab"), ("agg", "Agg"), ("malachi", "Mal"), ("genesis", "Gen"), ("iudae apost", "Iudae"), ("tobi", "Tob"), ("iudith", "Iudt"), ("ruth", "Ruth"), ("esdr", "Esd"), ("nehem", "Neh"), ("abdi", "Abd"), ("ion", "Ion"), ("titum", "Tit"), ("iacobi", "Iac")]
NBK = [("corinthi", "Cor"), ("samuel", "Sam"), ("regum", "Reg"), ("maccab", "Mac"), ("machab", "Mac"), ("paralip", "Par"), ("thessalon", "Thess"), ("timoth", "Tim"), ("petri", "Petr"), ("ioannis apostoli", "Io")]
def book(intro):
    t = na(intro or "").lower().replace(" aeae", "aeae").replace("mich ae", "michae").replace("agg ae", "aggae")
    n = "3" if "terti" in t else "2" if "secund" in t else "1"
    if "apocalyps" not in t:
        for k, b in NBK:
            if k in t:
                if b == "Io" and "epistul" not in t and "epistol" not in t: continue
                return f"{n} {b}"
    for k, b in BK:
        if k in t: return b
SIG = {"Philp": "Phil", "Apc": "Ap", "Dt": "Deut", "Pe": "Petr", "Pt": "Petr", "Il": "Ioel", "Eccli": "Sir", "IS": "Is", "Phm": "Philem", "Hab": "Hab", "Za": "Zach", "Zc": "Zach", "Mic": "Mich", "Iudc": "Iudc", "Th": "Thess", "Tb": "Tob", "Mal": "Mal", "Iudith": "Iudt", "Iudt": "Iudt", "Dn": "Dan", "Lv": "Lev", "So": "Soph", "Sph": "Soph", "Cn": "Cant", "Ct": "Cant", "Esr": "Esd", "Ezr": "Esd", "Hag": "Agg", "Prv": "Prov", "He": "Hebr", "Heb": "Hebr", "Mach": "Mac", "Iud": "Iudae", "Act": "Act", "Rm": "Rom", "Hbr": "Hebr", "Tm": "Tim", "Bar": "Bar", "Ioh": "Io", "Idt": "Iudt", "Gn": "Gen", "Ag": "Agg", "Idc": "Iudc", "Ne": "Neh", "Rt": "Ruth", "Philip": "Phil", "Nm": "Num", "PS": "Ps"}
def ref(s):
    s = re.sub(r"\s+", " ", (s or "").replace("—", "–").replace(" .", ".")).strip(" .")
    s = re.sub(r"(?i)^psalmus ", "Ps ", s); s = re.sub(r"(?i)^cant(?:icum|\.)? ", "", s)
    s = re.sub(r"\b([A-Z][A-Za-z]{1,6})\.?(?= \d)", lambda m: SIG.get(m[1], m[1]), s)
    s = re.sub(r"(?i)^cf\.? ", "cf. ", s); s = re.sub(r"(\d) ([a-k])\b(?! et)", r"\1\2", s); s = re.sub(r"\s*–\s*", "–", s)
    return s
_ref = ref
def ref(s):
    s = re.sub(r"\bPs (\d+),? ([AB])(?=$|[ ,;])", r"Ps \1\2", _ref(s)); s = re.sub(r"^((?:[1-3] )?[A-Z][a-z]+ \d+)\. (?=\d)", r"\1, ", s)
    m = re.match(r"^((?:cf\. )?(?:[1-3] )?[A-Z][a-z]+ \d.*?\d[a-k]{0,4}) (?!et\b|vel\b|cf\b|[a-k]\b)(?=[^\W\d_]{3})", s)      # titre collé à la référence
    return m[1] if m and ";" not in s[m.end():] else s
def isref(s): return bool(re.match(r"^(?:[Cc]f\.? ?)?(?:Cant(?:icum)? )?(?:[1-3] ?)?[A-Z][a-zA-Z]{0,6}\.? \d+", s or ""))
def join(parts):
    out = ""
    for p in parts:
        t = p[2].strip()
        if not t: continue
        if p[1] == "r": t = f"[{t}]"
        if out.endswith("-") and not out.endswith("--"): out = out[:-1] + t
        elif re.match(r"^[–—]{1,2}", t): out += "\n— " + re.sub(r"^[–—]+\s*", "", t)
        else: out += (" " if out else "") + t
    return re.sub(r"[ ]{2,}", " ", out).strip()
def join_preces(parts):
    """Chaque ligne nouvelle (après un point ou un tiret) devient un paragraphe."""
    t = join(parts)
    t = re.sub(r"(— [^\n]*?[.!?]) (?=[A-ZÁÉÍÓÚÆǼ])", r"\1\n", t)
    return re.sub(r"(?<=:) (?=[A-ZÁÉÍÓÚÆǼ][^\n]{5,80}[.!]\s*(?:[A-ZÁÉÍÓÚ]|$))", "\n", t, count=1)
KIND = {"ant": "antiphona", "antEv": "antiphona-evangelica", "hymnus": "hymnus", "lectioPrior": "lectio-prior", "lectioAltera": "lectio-altera", "lectioBrevis": "lectio-brevis", "responsorium": "responsorium", "responsoriumBreve": "responsorium-breve", "versus": "versus", "preces": "preces", "oratio": "oratio", "rubrica": "rubrica", "antRub": "rubrica", "evangelium": "evangelium"}
# lectures dont le livre est annoncé ailleurs (variantes sous condition) : relues sur le PDF
KNOWN = {"Vaticinium de filio David": ("1 Par 17, 1-15", "tempus-quadragesimae"), "Apostoli prædicant crucem": ("1 Cor 1, 18–2, 5", "tempus-quadragesimae"),
         "Grátiarum actio Deo": ("Sir 51, 1-17", "tempus-quadragesimae"), "Memores estis laboris nostri": ("1 Thess 2, 1-13. 19-20", "pro-papa-vel-episcopo"), "Felicitas iustorum apud": ("Sap 7, 7-16. 22-30", "tempus-quadragesimae"),
         "Iusti, veri filii Dei": ("Sap 5, 1-15", "tempus-quadragesimae"), "Doctrina Apostoli de episcoporum": ("Tit 1, 7-11; 2, 1-8", "pro-papa-vel-episcopo"), "Iudicia Domini in gentes": ("Am 1, 1–2, 3", None),
         "Qui permanet in doctrina": ("2 Io 1, 1-13", None), "In veritate ambulemus": ("3 Io 1, 1-15", None)}
LDAY = ["dominica", "feria-2", "feria-3", "feria-4", "feria-5", "feria-6", "sabbatum"]
COMM = {"dedication": "dedicationis", "mary": "beatae-mariae", "apostles": "apostolorum", "martyrs": "martyrum", "martyr": "unius-martyris", "pastors": "pastorum", "doctors": "doctorum", "virgins": "virginum", "holy-men": "sanctorum-virorum", "holy-women": "sanctarum-mulierum", "religious": "religiosorum", "works-of-mercy": "operum-misericordiae", "educators": "educatorum", "dead": "defunctorum", "mary-saturday": "sanctae-mariae-in-sabbato"}
def latin(k):
    a = k.split("/"); n = a[0]
    ld = lambda x: LDAY[int(x)] if x.isdigit() and len(x) == 1 else x
    if n == "season":
        return "tempus/" + {"advent-1": "adventus-1", "advent-2": "adventus-2", "christmas-1": "nativitas-1", "christmas-2": "nativitas-2", "lent-1": "quadragesima-1", "lent-2": "quadragesima-2", "easter-1": "pascha-1", "easter-2": "pascha-2"}[a[2]]
    if n == "advent": return "/".join(["adventus", a[1]] + [ld(x) for x in a[2:]])
    if n == "christmas": return "nativitas/" + {"day": "12-25", "holy-family": "sancta-familia", "sunday-2": "dominica-2"}.get(a[1], a[1])
    if n == "epiphany": return "epiphania/" + {"0": "sollemnitas", "baptism": "baptisma-domini"}.get(a[1], ld(a[1]))
    if n == "lent": return "/".join(["quadragesima", {"0": "cineres", "6": "hebdomada-sancta"}.get(a[1], a[1]), ld(a[2])])
    if n == "triduum": return "triduum/" + {"thu": "feria-5", "fri": "feria-6", "sat": "sabbatum"}[a[1]]
    if n == "easter": return "/".join(["pascha"] + ([a[1], ld(a[2])] if len(a) > 2 else [{"ascension": "ascensio", "pentecost": "pentecostes"}[a[1]]]))
    if n == "ot": return "/".join(["per-annum"] + ([a[1], "hebdomada" if a[2] == "week" else ld(a[2])] if len(a) > 2 else [{"trinity": "trinitas", "corpus-christi": "corpus-christi", "sacred-heart": "cor-iesu"}[a[1]]]))
    if n == "saints": return "/".join(["sancti"] + [{"immaculate-heart": "cor-immaculatum"}.get(x, x) for x in a[1:]])
    if n == "common": return "/".join(["commune", a[1], COMM[a[2]]] + a[3:])
    if n == "psalter": return "/".join(["psalterium", a[1]] + (["complementaria"] if a[2] == "complementary" else [a[2], ld(a[3])]))
    if n == "compline": return f"completorium/{a[1]}/" + {"saturday": "post-1-vesperas", "sunday": "post-2-vesperas", "monday": "feria-2", "tuesday": "feria-3", "wednesday": "feria-4", "thursday": "feria-5", "friday": "feria-6"}[a[2]]
    raise SystemExit(k)
def slug(x):
    y = slug0(x)
    return {"temporequadragesimae": "tempore-quadragesimae", "temporepaschali": "tempore-paschali", "tempore-quadragesime": "tempore-quadragesimae", "tempore-vero-paschali": "tempore-paschali"}.get(y, y)
def slug0(x): return re.sub(r"[^a-z0-9]+", "-", na(x).lower()).strip("-")
EV = {"matth": "Mt", "marc": "Mc", "luc": "Lc", "ioan": "Io"}
stat = collections.Counter(); odd = []
def source(red):
    """sépare les lignes rouges : (source) et titre"""
    src, title, inp = [], [], False
    for r in red:
        if re.match(r"^\(", r) or inp:
            src.append(r); inp = not re.search(r"\)\.?$", r)
        else: title.append(r)
    s = re.sub(r"-\s(?=[a-zà-ÿ])", "", " ".join(src)).strip()
    return re.sub(r"^\(|\)\.?$", "", s).strip(), " ".join(title)
def elems(els, hour):
    R, T = [], []
    cur = None; curn = None; pend = None
    for e in els:
        k = e["k"]
        if k == "psalmodia": continue
        if k == "lectioPrior" and e.get("alt") and not e.get("red", [])[1:] and not e.get("intro"): pend = e.get("cond"); continue
        if k == "lectioPrior" and pend: e = dict(e, cond=pend); pend = None
        if k == "psalmus":
            rr = ref(re.sub(r"^Canticum [IVX]+\b\s*", "", e["ref"]) or e.get("title") or "")
            if re.match(r"^Canticum [IVX]+\b\s*$", e["ref"]): rr = ref((e.get("title") or "").split(" ~ ")[0])
            cur = rr; m = re.match(r"^Ps (\d+(?: ?[AB])?)(?: \((\d+)(?: ?[AB])?\))?(.*)$", rr)
            r = dict(type="psalmus" if m else "canticum")
            if m:
                r["psalm"] = m[1].replace(" ", ""); rest = m[3].strip(" ,;")
                ab = re.match(r"^([AB])\b[ ,]*(.*)$", rest)
                if ab: r["psalm"] += ab[1]; rest = ab[2]
                if rest: r["verses"] = rest.strip()
                elif e.get("first") and hour != "": r["verses"] = f"{e['first']}-{e['last']}" if e.get("last") else None
                r["ref"] = f"Ps {r['psalm']}" + (f", {rest}" if rest else "")
                r = {a: b for a, b in r.items() if b}
            else: r["ref"] = rr
            t = dict(r); 
            if e.get("title"): t["title"] = e["title"]
            R.append(r); T.append(t); stat[r["type"]] += 1; cur = r; continue
        if k == "div" and cur is None:
            if e.get("body"):
                R.append(dict(type="oratio", n=e.get("n"))); T.append(dict(type="oratio", n=e.get("n"), text=e["body"]))
            continue
        if k == "div":
            v = f"{e['first']}-{e['last']}" if e.get("first") and e.get("last") else e.get("first")
            base = dict(type=(cur or {}).get("type", "psalmus"), part=e.get("n"))
            if cur:
                base["ref"] = cur["ref"].split(",")[0] + (f", {v}" if v else "")
                if cur.get("psalm"): base["psalm"] = cur["psalm"]
            if v: base["verses"] = v
            # la première division remplace l'annonce du psaume entier
            if cur is not None and R and R[-1] is cur: 
                t = T[-1]; 
                if t.get("title"): tt = dict(base, title=t["title"])
                else: tt = dict(base)
                R[-1], T[-1] = base, tt
                cur = dict(base); cur["ref"] = t["ref"]
            else: R.append(base); T.append(dict(base))
            continue
        r = dict(type=KIND[k]); t = dict(r)
        if k in ("ant", "antEv"):
            if e.get("n"): r["n"] = t["n"] = e["n"]
            t["text"] = e.get("text")
            if k == "ant" and e.get("cond"): r["when"] = t["when"] = slug(e["cond"])
            if k == "ant" and not e.get("text") and (e.get("label") or "").startswith("Antiphona"): continue
            if k == "ant" and not e.get("n") and not e.get("cond"):
                key = lambda z: re.sub(r"\W", "", na(str(z)).lower())[:14]
                if any(x["type"] == "antiphona" and key(x.get("text")) == key(e.get("text")) for x in T): continue
            if k == "ant" and len(T) and not e.get("n"):           # répétition après le psaume
                prev = next((x for x in reversed(T) if x["type"] == "antiphona"), None)
                if prev and re.sub(r"\W", "", str(prev.get("text"))) == re.sub(r"\W", "", str(e.get("text"))): continue
        elif k == "hymnus":
            inc = re.sub(r",? ?\d{2,4}\.?.*$", "", e.get("incipit") or "").strip(" ,.;")
            inc = re.sub(r",? ut (ad|in) .*$", "", inc)
            if not inc or re.match(r"(?i)(officio conv|singulis|ut in|de )", inc): r["fromSeason"] = t["fromSeason"] = True
            else: r["incipit"] = t["incipit"] = inc
        elif k in ("lectioPrior",):
            b = book(e.get("intro")); red = [x for x in (e.get("red") or []) if x.rstrip(":") != e.get("cond")]
            vv = next((x for x in red if re.match(r"^(?:[Cc]f\. ?)?\d+(?:,|[-–. ]|$)", x)), None) or next((x for x in red if isref(x)), None)
            title = " ".join(x for x in red if x is not vv)
            kn = next((v for kk, v in KNOWN.items() if kk in " ".join(red)), None)
            if not b and vv and not isref(vv) and not kn or re.match(r"(Sicubi|Sumantur|Dicitur una)", title) and not b and not kn:
                T.append(dict(type="rubrica", text=" ".join(red))); R.append(None); continue
            if (e.get("intro") or "").startswith("Ex Allocut"):
                r = dict(type="lectio-altera", author=e["intro"], source="Allocutio habita Nazareth 5 ianuarii 1964", incipit=e.get("incipit")); R.append(r); T.append(dict(r, title="Exemplum Nazareth")); stat[r["type"]] += 1; continue
            if kn and not b or kn and b in ("2 Io", "3 Io"):
                r["ref"] = kn[0]
                if kn[1]: r["when"] = kn[1]
            elif vv and isref(vv): r["ref"] = ref(vv)
            elif b and vv:
                r["ref"] = ref(f"{b} {vv}") if not (b in ("Iudae", "2 Io", "3 Io") and "," not in vv) else ref(f"{b} 1, {vv}")
            else: odd.append(("prior", hour, e.get("intro"), red))
            if e.get("cond") and not r.get("when"): r["when"] = slug(e["cond"])
            if e.get("alt"): r["alt"] = True
            t.update(r); t["title"] = title; t["announce"] = e.get("intro")
        elif k == "lectioAltera":
            if (e.get("incipit") or "Te Deum").startswith("Te Deum") and not e.get("intro"):
                T.append(dict(type="rubrica", text=e.get("incipit") or "")); R.append(None); continue
            src, title = source([x for x in (e.get("red") or []) if x.rstrip(":") != e.get("cond")])
            r["author"] = e.get("intro")
            if e.get("cond"): r["when"] = slug(e["cond"])
            if e.get("alt"): r["alt"] = True
            if src: r["source"] = src
            r["incipit"] = e.get("incipit"); t.update(r); t["title"] = title
        elif k == "lectioBrevis":
            red = e.get("red") or []
            if red and red[0].startswith("(Oratio 43"):
                src, title = source(red); r = dict(type="lectio-altera", author="Ex Oratiónibus sancti Gregórii Nazianzéni epíscopi", source=src); R.append(r); T.append(dict(r, title=title)); stat[r["type"]] += 1; continue
            rr = next((x for x in red if isref(x)), None)
            if rr: r["ref"] = ref(rr)
            else: odd.append(("brevis", hour, red))
            t.update(r); t["incipit"] = e.get("incipit")
        elif k in ("responsorium", "responsoriumBreve", "versus"):
            rf = [x for x in (e.get("ref") or []) if x != "BREVE" and not x.startswith("Oratio")]
            rf = [x for x in rf if isref(x)]
            if rf: r["ref"] = ref("; ".join(rf))
            t.update(r); t["text"] = e.get("text")
        elif k == "evangelium":
            b = next((v for q, v in EV.items() if q in na(e["intro"]).lower()), None)
            if b and e.get("ref"): r["ref"] = ref(e["ref"] if e["ref"][0].isalpha() else f"{b} {e['ref']}")
            t.update(r)
        elif k in ("preces", "oratio"):
            t["text"] = join_preces(e["parts"]) if k == "preces" else join(e["parts"])
            if k == "oratio":
                for w, body in split_oratio(t["text"]) or [(None, t["text"])]:
                    a = dict(type="oratio"); 
                    if w: a["when"] = w
                    R.append(a); T.append(dict(a, text=body)); stat["oratio"] += 1
                continue
        elif k in ("rubrica", "antRub"):
            t["text"] = e.get("text") or " ".join(e.get("rub", []))
            R.append(None); T.append(t); continue
        if k in ("antEv", "hymnus", "responsoriumBreve", "lectioBrevis") and e.get("cond"): r["when"] = t["when"] = slug(e["cond"])
        if k == "hymnus" and e.get("stanzas") and not r.get("fromSeason"): t["_stanzas"] = e["stanzas"]
        if k == "lectioAltera" and e.get("body"): t["_body"] = e["body"]
        if e.get("split"): r["alt"] = t["alt"] = True
        stat[r["type"]] += 1
        R.append(r); T.append(t)
    # même longueur dans les deux fichiers : les rubriques n'existent que dans les textes
    for t in T:
        if hour != "textus" and t["type"] == "rubrica" and len(t.get("text") or "") > 600: t["text"] = None
        if t["type"].startswith("antiphona") and isinstance(t.get("text"), str): t["text"] = re.sub(r"(?s)\s*Nunc dim[ií]ttis servum.*$", "", t["text"])
    pairs = [(a, b) for a, b in zip(R, T) if a is not None]
    return [a for a, _ in pairs], T
def split_oratio(txt):
    """« [Pro papa:] … [Vel:] … » -> [(condition, texte)]"""
    txt = re.sub(r"\s*\[LECTIO .*$", "", txt, flags=re.S)          # vigile pascale : la lecture suit l'oraison
    ps = re.split(r"\[([^\]]*)\]", txt); out = []; cond = None; rub = None
    if ps[0].strip(): out.append((None, ps[0].strip()))
    for c, body in zip(ps[1::2], ps[2::2]):
        c = c.strip().rstrip(":.")
        if not body.strip():
            if c.startswith(("Pro ", "Extra", "In ")) or c.startswith("Tempore"): cond = slug(c)
            continue
        if len(c) > 60 or c.startswith("Oratio propria"): w = cond
        elif re.match(r"(?i)vel", c): w = "vel" if not re.search(r"pro ", c) else slug(c)
        else: w = slug(c)
        cond = None
        if w and not re.match(r"pro-|vel|in-ipsa|extra|tempore|post-ascen|in-sollemn|triduo|dominicis", w):
            if out: continue                                        # rubrique ou hymne qui suit l'oraison
            w = None
        out.append((w, body.strip()))
    return out
# « De Communi pastorum: pro papis, 1536, vel virginum, 1580, præter sequentia » -> liste structurée
CN = [("dedicationis", "dedicationis"), ("b. mari", "beatae-mariae"), ("apostolorum", "apostolorum"), ("plurimorum martyrum", "martyrum"), ("unius martyris", "unius-martyris"), ("martyrum", "unius-martyris"),
      ("pastorum", "pastorum"), ("doctorum", "doctorum"), ("virginum", "virginum"), ("sanctorum", "sanctorum-virorum"), ("sanctarum", "sanctarum-mulierum")]
def commune(note):
    m = list(re.finditer(r"De [Cc]ommuni (.*)$", note or "", re.S))
    if not m: return None
    raw = na(m[-1][1]).lower(); raw = re.sub(r",? ?praeter sequentia.*$", "", raw, flags=re.S).replace("virg. ", "")
    out = []
    for i, piece in enumerate(re.split(r",? ?(?:\d{3,4})?,? ?\b(vel|et)\b (?:de communi )?(?!sociorum)", raw)):
        if piece in ("vel", "et"): rel = piece; continue
        c = next((k for a, k in CN if piece.startswith(a)), None)
        pro = re.search(r"pro (.*?)(?:,|\.|\d|$)", piece)
        if c is None and pro and out: c = out[-1]["commune"]
        if c is None: odd.append(("commune", note[-90:])); continue
        o = dict(commune=c)
        if pro:
            q = slug(pro[1]); q = {"iis-qui-opera-misericordiae-exercuerunt": "operum-misericordiae", "iis-quae-opera-misericordiae-exercuerunt": "operum-misericordiae", "iis-quae-opera-misericordia-exercuerunt": "operum-misericordiae", "religiosis": "religiosorum", "educatoribus": "educatorum", "episcopis": "pro-episcopo", "presbyteris": "pro-presbytero", "papis": "pro-papa"}.get(q, "pro-" + q if not q.startswith("pro-") else q)
            o["pro"] = q
        if i and rel == "et": o["et"] = True
        out.append(o)
    return out
PRES = ("vigiliae", "ordinarium", "appendix", "antiphonae-evangelicae", "orationes-dominicales")
refs, texts, seen = {}, {}, collections.Counter(); st = {"w": 1}; skipped = []
for i, x in enumerate(O):
    k = key_of(i, x, st)
    if k: k = latin(k)
    elif x["page"] > 500 and x["title"]:
        sd = " ".join(x["side"]); sl = slug(" ".join(x["title"]))[:70]
        if "Cantica et Evang" in sd: k = f"vigiliae/{x['vol']}/{sl}"
        elif x["side"] and x["side"][0] == "Ordinarium" : k = f"ordinarium/{x['vol']}/{sl}"
        elif "Appendix" in sd or x["title"][0] in ("ANTIPHONÆ",) or "Intercessiones" in sd or "Formul" in sd:
            k = f"appendix/{x['vol']}/{slug(sd.replace('Appendix', ''))[:40]}/{sl}" if "Appendix" in sd else f"antiphonae-evangelicae/{x['vol']}"
        if k and "/appendix/appendix" in k: k = None
    if x["title"] and "ORATIONES DOMINICALES" in " ".join(x["title"]): k = f"orationes-dominicales/{x['vol']}"
    if not k:
        if any(h["hour"] != "intro" for h in x["hours"]): skipped.append((i, x["page"], " / ".join(x["title"])[:40]))
        continue
    seen[k] += 1
    if seen[k] > 1: k = f"{k}/{seen[k]}"
    Ra = dict(volume=x["vol"], page=x["page"], hours={}); Ta = dict(volume=x["vol"], page=x["page"], title=x["title"], hours={})
    if x["rank"] and k.startswith("sancti"): Ta["rank"] = x["rank"]
    for h in x["hours"]:
        hn = h["hour"]
        if hn == "intro" and (k.startswith("completorium") or "complementaria" in k): hn = "completorium" if k.startswith("completorium") else "media"
        elif hn == "intro" and k.split("/")[0] in ("vigiliae", "ordinarium", "appendix", "antiphonae-evangelicae", "orationes-dominicales"): hn = "textus" if k.split("/")[0] != "vigiliae" else "vigilia"
        elif hn == "intro":
            bio = [e["text"] for e in h["els"] if e["k"] == "rubrica" and e.get("text")]
            if bio:
                Ta["notice"] = "\n".join(bio)
                if k.startswith("sancti"):
                    c = commune(" ".join(bio))
                    if c: Ra["commune"] = Ta["commune"] = c
            if not any(e["k"] in ("lectioAltera",) for e in h["els"]): continue
            hn = "lectionis"
        hn = {"completorium": "completorium"}.get(hn, hn)
        # Complies du vol. II : antiennes imprimées sur la ligne de « PSALMODIA », une par temps
        els = []
        for e in h["els"]:
            els.append(e)
            if e["k"] == "psalmodia":
                tx = re.sub(r"Tempore ?(Quadrag|pasch)", r"Tempore \1", e.get("text", ""))
                for c, nb, a in re.findall(r"(Tempore \w+): Ant\. (?:(\d) )?(.*?)(?= Tempore \w+: Ant|$)", tx):
                    els.append(dict(k="ant", p=e["p"], label=f"Ant. {nb}".strip(), n=int(nb) if nb else None, text=a.strip(), cond=c, psalmody=True))
            if e["k"] == "rubrica" and (e.get("text") or "").startswith("Antiphona I Tempore Quadragesimæ:"):
                els.pop()
                for c, a in re.findall(r"(Tempore \w+): (.*?)(?= Tempore \w+:|$)", e["text"]): els.append(dict(k="ant", p=e["p"], label="Ant. 1", n=1, text=a.strip(), cond=c, psalmody=True))
            if e["k"] == "hymnus" and e.get("incipit") == "Officio": e["incipit"] = "Officio conveniens."; e["label"] = "HYMNUS Officio conveniens."
        r, t = elems(els, hn)
        if hn in Ra["hours"]: Ra["hours"][hn] += r; Ta["hours"][hn] += t
        else: Ra["hours"][hn] = r; Ta["hours"][hn] = t
    Ra["hours"] = {a: b for a, b in Ra["hours"].items() if b}
    refs[k], texts[k] = Ra, Ta
# Titres mal imprimés dans le PDF (« LECTIO PRIMA », « LECTION PRIOR », titre « V » de psaume perdu) : relus sur la page
def patch(key, hour, e, test):
    for D in (refs, texts):
        L = D[key]["hours"][hour]
        if any(x["type"] == e["type"] and x.get("ref") == e["ref"] for x in L): continue
        L.insert(next(i for i, x in enumerate(L) if test(x)), dict(e))
for key, r in (("quadragesima/5/feria-2", "Hebr 2, 5-18"), ("per-annum/7/feria-3", "Eccle 3, 1-22"), ("per-annum/12/dominica", "1 Sam 16, 1-13"), ("per-annum/32/dominica", "Dan 1, 1-21")):
    patch(key, "lectionis", dict(type="lectio-prior", ref=r), lambda x: x["type"] == "responsorium")
for v in "1234":
    for w, d, p, vs in (("1", "feria-5", "17", "36-46"), ("4", "sabbatum", "77", "52-64"), ("3", "feria-5", "88", "47-53")):
        if v in "34" and p == "77": continue
        key = f"psalterium/{v}/{w}/{d}"; e = dict(type="psalmus", psalm=p, verses=vs, part="V", ref=f"Ps {p}, {vs}")
        seen = []
        patch(key, "lectionis", e, lambda x: x["type"] == "antiphona" and x.get("n") == 3)
patch("psalterium/2/1/feria-6", "media", dict(type="psalmus", psalm="25", ref="Ps 25"), lambda x: x.get("psalm") == "27")
# Tierce imprimée sous « Ad Horam mediam » sans titre propre
for D in (refs, texts):
    for k, o in D.items():
        H = o["hours"]
        if "tertia" not in H and "sexta" in H and any(e["type"] == "lectio-brevis" for e in H.get("media", [])): H["tertia"] = H.pop("media")
# Références mal imprimées ou coupées, remises en forme
FIX = {"2, 8-14; 8, 6-7": "Cant 2, 8-14; 8, 6-7", "1 Sam 31, 1-4; 2": "1 Sam 31, 1-4; 2 Sam 1, 1-16", "Is 51, 17–52, 1-2. 7-10": "Is 51, 17–52, 2. 7-10", "Act 6, 8–7, 1-2. 44-60–8, 1": "Act 6, 8–7, 2. 44–8, 1",
       "Num 12, 16–13, 1-3a. 17-33": "Num 12, 16–13, 3a. 17-33", "Sir 44 1b-2. 16–45, 6": "Sir 44, 1b-2. 16–45, 6", "1 IO 3, 17-18": "1 Io 3, 17-18"}
for D in (refs, texts):
    for o in D.values():
        for L in o["hours"].values():
            for e in L:
                r = e.get("ref")
                if not r: continue
                r = FIX.get(r, r)
                if r.startswith("Tob 13, 8-11"): r = "Tob 13, 8-11. 13-14ab. 15-16ab"
                e["ref"] = r
# Cantique d'Ap 19 : les « ℟. Allelúia » intercalés ne sont pas des versets ; antienne 2 avant un psaume « V » : ôter le début du psaume
CUT = {"psalterium/%s/1/feria-5": "Déxtera tua, Dómine, suscépit me", "psalterium/%s/3/feria-5": "Ego sum radix et genus David, stella spléndida et matutína", "psalterium/%s/4/sabbatum": "Indúxit eos Dóminus in montem sanctificatiónis suæ"}
for D in (refs, texts):
    for o in D.values():
        for hn, L in o["hours"].items():
            i = next((i for i, e in enumerate(L) if e.get("ref") and "Ap 19, 1-2" in e["ref"]), None)
            if i is None: continue
            j = i + 1; drop = []
            while j < len(L) and L[j]["type"] in ("versus", "rubrica"):
                if L[j]["type"] == "versus" or L[j].get("text") == "(R": drop.append(j)
                j += 1
            for q in reversed(drop): del L[q]
for v in "1234":
    for k, c in CUT.items():
        for e in texts[k % v]["hours"]["lectionis"]:
            if c and e["type"] == "antiphona" and e.get("n") == 2 and str(e.get("text")).startswith(c[:20]): e["text"] = c + "."
# Variantes imprimées sans titre reconnu, relues dans les textes
for D in (refs, texts):
    for k, hn in (("martyrum", "vesperae1"), ("martyrum", "laudes"), ("martyrum", "vesperae2"), ("unius-martyris", "laudes"), ("unius-martyris", "vesperae2")):
        a = [e for e in D["commune/2/" + k]["hours"][hn] if e["type"] == "antiphona-evangelica"]
        if len(a) == 2 and not a[0].get("when"): a[0]["when"] = "tempore-quadragesimae"; a[1]["when"] = "tempore-paschali"
    for v in "1234":
        L = D[f"commune/{v}/defunctorum"]["hours"]["laudes"]
        a = [e for e in L if e["type"] == "antiphona" and e.get("n") == 3]
        if len(a) == 2: a[1].update(when="vel", alt=True)
        for e in L:
            if e.get("ref") == "Ps 150": e.update(when="vel", alt=True)
    a = [e for e in D["sancti/4/08-15"]["hours"]["laudes"] if e["type"] == "antiphona" and e.get("n") == 3]
    if len(a) == 2: a[0]["n"] = 2
    for e in D["commune/1/defunctorum"]["hours"]["tertia"]:
        if e["type"] == "lectio-brevis" and not e.get("ref"): e["ref"] = "2 Mac 7, 9b"
# Veillée pascale : les lectures sont imprimées sous des titres propres (LECTIO PRIMA…)
for D in (refs, texts):
    L = D["pascha/1/dominica"]["hours"]["lectionis"]
    lec = lambda r: dict(type="lectio-prior", ref=r)
    ps = lambda p, v, r: dict(type="psalmus", psalm=p, verses=v, ref=r)
    if not any(e["type"] == "lectio-prior" for e in L):
        o = [i for i, e in enumerate(L) if e["type"] == "oratio"]; a = [i for i, e in enumerate(L) if e["type"] == "antiphona"]
        a2 = [i for i in a if o[0] < i < o[1]]; a3 = [i for i in a if i > o[1]]
        ins = [(a[0], lec("Ex 14, 15–15, 1")), (o[0] + 1, lec("Ez 36, 16-28")), (a2[0] + 1, ps("41", "2-3. 5bcd", "Ps 41, 2-3. 5bcd")), (a2[0] + 1, ps("42", "3-4", "Ps 42, 3-4")), (o[1] + 1, lec("Rom 6, 3-11"))]
        for pos, e in sorted(ins, key=lambda x: -x[0]) if False else reversed(ins): L.insert(pos, e)
for k in [q for q in refs if q.startswith("sancti") and not texts[q]["hours"] and texts[q].get("notice", "x") in ("ˆ",)]:
    refs[k], texts[k] = refs.pop(k + "/2"), texts.pop(k + "/2")
# Sainte Marie le samedi : oraisons numérotées et antiennes imprimées à la suite → une entrée chacune
for k in [x for x in texts if x.endswith("sanctae-mariae-in-sabbato")]:
    for hn, L in texts[k]["hours"].items():
        RL = refs[k]["hours"][hn]; nl, nr, i = [], [], -1
        for e in L:
            if e["type"] == "rubrica": nl.append(e); continue
            i += 1; parts = None; tx = e.get("text") if isinstance(e.get("text"), str) else ""
            if e["type"] == "oratio" and re.match(r"1 ", tx): parts = [x.strip() for x in re.split(r"(?:^|(?<=\.) )\d (?=[A-ZÁÉ])", tx) if x.strip()]
            elif e["type"] == "antiphona-evangelica": parts = [x.strip() for x in re.split(r" (?=Benedícta es tu|Per te, immac|Ave, María, grátia|Sancta et immac|Tu glória)", tx)]
            if not parts or len(parts) < 2: nl.append(e); nr.append(RL[i]); continue
            for j, x in enumerate(parts):
                w = {"when": "vel"} if j else {}
                nl.append({**e, **w, "text": x}); nr.append({**RL[i], **w})
        texts[k]["hours"][hn] = nl; refs[k]["hours"][hn] = nr
# Réparations communes aux deux fichiers : élément des références et élément des textes vont par paires
for k in texts:
    for hn in texts[k]["hours"]:
        RL = iter(refs[k]["hours"].get(hn, [])); pairs = [(e, None if e["type"] == "rubrica" else next(RL)) for e in texts[k]["hours"][hn]]
        new = []
        for e, r in pairs:
            pv = next((x for x in reversed(new) if x[1] is not None), (None, None))[0]
            # « Loco responsorii dicitur: Ant. » : tient la place du répons bref
            if r is not None and e["type"] == "antiphona" and pv and pv["type"] == "lectio-brevis":
                for d in (e, r): d["type"] = "responsorium-breve"; d["loco"] = True
            if k.startswith("tempus/pascha") and hn == "completorium" and e["type"] == "antiphona":
                for d in (e, r): d["type"] = "responsorium-breve"; d["loco"] = True; d["when"] = "per-octavam-paschae"
            if e["type"] == "versus" and re.match(r"℟\. ?Deo gr[aá]tias, allel", e.get("text") or ""):
                for d in (e, r): d["type"] = "dimissio"
            # Répons bref coupé en deux versets
            if e["type"] == "versus" and " * " in (e.get("text") or "") and pv and (pv["type"] == "lectio-brevis" or pv.get("cut")) and hn in ("laudes", "vesperae", "vesperae1", "vesperae2") and not k.startswith(("ordinarium", "psalterium")):
                if pv["type"] == "responsorium-breve" and pv.get("cut"): pv["text"] += " " + e["text"]; continue
                for d in (e, r): d["type"] = "responsorium-breve"
                e["cut"] = True
            if k.startswith("completorium") and e["type"] == "versus":
                if e["text"].startswith("℟"):
                    for d in (e, r): d["type"] = "responsorium-breve"; d["when"] = "tempore-paschali"
                elif pv and pv["type"] == "responsorium-breve": pv["text"] += " " + e["text"]; continue
            # Avant ou après l'Ascension (vendredi et samedi de la 6e semaine)
            if k.startswith("pascha/6/") and r is not None:
                tx = e.get("text") or ""; seen_or = any(x["type"] == "oratio" for x, _ in new)
                if e["type"] == "responsorium-breve" and not tx: continue
                w = None
                if e["type"] == "hymnus" and e.get("incipit") == "ante Ascensionem": continue   # renvoi : l'hymne vient du temps
                if e["type"] == "preces" and tx.startswith("[Ante Ascensionem:]"): e["text"] = tx[19:].strip()
                # Le livre donne d'abord le texte d'avant l'Ascension, puis celui d'après.
                if e["type"] in ("preces", "oratio") and k in ("pascha/6/feria-6", "pascha/6/sabbatum") and hn in ("laudes", "vesperae"):
                    w = "post-ascensionem" if any(x["type"] == e["type"] for x, _ in new) else "ante-ascensionem"
                if w: e["when"] = r["when"] = w
            # Saints en Carême ou en Avent : antienne du cantique évangélique, pour la seule mémoire ajoutée à l'office du jour
            if k.startswith("sancti/") and hn in ("laudes", "vesperae") and e["type"] == "antiphona" and not e.get("n") and not any(x["type"] in ("psalmus", "canticum", "lectio-brevis") for x in texts[k]["hours"][hn]):
                for d in (e, r): d["type"] = "antiphona-evangelica"; d["when"] = "pro-commemoratione"
            # Antienne répétée après les psaumes
            if hn in ("tertia", "sexta", "nona") and e["type"] == "antiphona" and any(x["type"] == "antiphona" and x.get("text") == e.get("text") for x, _ in new): continue
            # Hymne de tierce, sexte ou none imprimée sous un titre commun « HYMNUS »
            if e["type"] == "rubrica" and hn in ("tertia", "sexta", "nona") and not new and k.split("/")[0] in ("triduum", "tempus") and "Amen" in (e.get("text") or ""):
                inc = " ".join(e["text"].split()[:4]).rstrip(",;"); r = dict(type="hymnus", incipit=inc)
                e = dict(type="hymnus", incipit=inc, _stanzas=[dict(lines=[e["text"]])])
            new.append((e, r))
        for e, _ in new: e.pop("cut", None)
        # Temps pascal : « Ant. Allelúia » aux petites heures du psautier (avalée par la rubrique)
        if k.startswith("psalterium/2/") and hn == "media" and "complementaria" not in k and not any(e["type"] == "antiphona" for e, _ in new):
            a = dict(type="antiphona", when="tempore-paschali")
            at = next(i for i, (e, _) in enumerate(new) if e["type"] in ("psalmus", "canticum"))
            new.insert(at, (dict(a, text="Allelúia, allelúia, allelúia."), dict(a)))
        texts[k]["hours"][hn] = [e for e, _ in new]; refs[k]["hours"][hn] = [r for _, r in new if r is not None]
# Antiennes finales à la Vierge (fin des complies) : imprimées d'un seul bloc dans l'Ordinaire de chaque volume.
# On les sépare : une entrée par antienne ; le Regina cæli (vol. II) est pour le temps pascal.
finales = []
for v in "2341":
    for e in texts.get(f"ordinarium/{v}/canticum-evangelicum/3", {}).get("hours", {}).get("textus", []):
        tx = e.get("text") or ""
        if e["type"] != "rubrica" or not tx.startswith("Deinde dicitur una ex"): continue
        body = re.sub(r"^Deinde dicitur una ex[^:.]*[:.]\s*", "", tx)
        body = re.sub(r"\s*Vel etiam aliæ antiphonæ.*$", "", body)
        for part in re.split(r"\s*(?:Vel alia:|ALIA|Alia)\s+|\s*(?=Tempore paschali:)", body):
            when = "tempore-paschali" if part.startswith("Tempore paschali:") else None
            part = re.sub(r"^Tempore \w+:\s*", "", part).strip()
            inc = " ".join(part.split()[:3]).rstrip(",;")
            if part and not any(f["incipit"] == inc for f in finales): finales.append(dict(type="antiphona-finalis", incipit=inc, text=part, when=when or "extra-tempus-paschale"))
if finales:
    refs["antiphonae-finales"] = dict(volume=2, page=878, hours=dict(completorium=[{k: x for k, x in f.items() if k != "text"} for f in finales]))
    texts["antiphonae-finales"] = dict(volume=2, page=878, title=["Antiphonæ finales ad B. Mariam Virginem"], hours=dict(completorium=finales))
    print("antiennes finales", [f["incipit"] for f in finales])
# Oraisons : destinataire et famille de conclusion, d'après la fin imprimée
ENDS = re.compile(r"(Per D[oó]minum|Per Christum|Qui vivis|Qui tecum|Qui vivit)[^.]*\.?")
for k, o in texts.items():
    for hn, L in o["hours"].items():
        RL = refs[k]["hours"].get(hn, []); i = -1
        for e in L:
            if e["type"] == "rubrica": continue
            i += 1
            if e["type"] != "oratio": continue
            tx = e.get("text") or ""
            if tx.rstrip().endswith("Pater noster."): e["type"] = RL[i]["type"] = "preces"; continue
            ms = list(ENDS.finditer(tx))
            z = na(ms[-1].group(1)) if ms else "Per Dominum"
            fam = {"Qui vivis": "qui-vivis", "Qui tecum": "qui-tecum", "Qui vivit": "qui-tecum"}.get(z, "per-filium")
            ad = "filius" if fam == "qui-vivis" else "pater"
            for d in (e, RL[i]): d["ad"] = ad; d["conclusio"] = fam
            if ms:                                      # texte sans sa conclusion abrégée ni ce qui la suit
                e["text"] = tx[:ms[-1].end()].strip(); e["body"] = tx[:ms[-1].start()].strip()
# Psaumes et cantiques : doxologie « Gloria Patri », sauf le cantique des trois enfants (Dan 3, 57-88)
for D in (refs, texts):
    for o in D.values():
        for L in o["hours"].values():
            for e in L:
                if e["type"] in ("psalmus", "canticum") and e.get("ref", "").startswith("Dan 3, 57-88"): e["doxologia"] = "propria"
# Corps des hymnes et des lectures patristiques : fichier privé à part, jamais dans les paquets
bodies = {}
for k, o in texts.items():
    for hn, L in o["hours"].items():
        i = -1
        for e in L:
            if e["type"] != "rubrica": i += 1
            st, bd = e.pop("_stanzas", None), e.pop("_body", None)
            if bd and e.get("author") and na(bd[0]).startswith(na(e["author"])): bd[0] = bd[0][len(e["author"]):].strip(); bd = [x for x in bd if x]
            if st:
                
                while len(st) > 1 and len(st[-1]["lines"]) == 1: st[-2]["lines"] += st.pop()["lines"]   # « Amen » isolé
                cnt = collections.Counter(len(x["lines"]) for x in st)
                size = max(cnt, key=lambda z: (cnt[z], -z)); new = []
                for x in st:
                    n = len(x["lines"])
                    if n > size and n % size == 0 and size >= 3:          # strophes soudées par un saut de page
                        for j in range(0, n, size): new.append(dict(x, lines=x["lines"][j:j + size]))
                    else: new.append(x)
                if not any(len(x["lines"]) in (3, 5, 6, 7) for x in new) and any(len(x["lines"]) > 4 for x in new):
                    new = [dict(x, lines=x["lines"][j:j + 4]) for x in new for j in range(0, len(x["lines"]), 4)] if all(len(x["lines"]) % 4 == 0 for x in new) else new
                for x in new:
                    if x.get("when"): x["when"] = slug(x["when"])
                if len(new) > 2 and re.search(r"(?i)patr|trin|deit|spirit|fili|christ|iesu|tibi|genit", na(" ".join(new[-1]["lines"]))): new[-1]["doxology"] = True
                st = new
            if st or bd: bodies[f"{k}|{hn}|{i}"] = dict(type=e["type"], incipit=e.get("incipit"), author=e.get("author"), source=e.get("source"), title=e.get("title"), **({"stanzas": st} if st else {"paragraphs": bd}))
if len(sys.argv) > 4: json.dump(bodies, open(sys.argv[4], "w"), ensure_ascii=False, indent=2)
def dump(d, path):
    """Indented JSON: easy to read and review."""
    with open(path, "w", encoding="utf8") as f: json.dump(d, f, ensure_ascii=False, indent=2); f.write("\n")
dump(refs, sys.argv[2])
dump(texts, sys.argv[3])
print(len(refs), "offices ;", dict(stat)); print("ignorés", skipped); print("à voir", len(odd))
for o in odd: print("  ", str(o)[:170])
