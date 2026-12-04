"""Prières propres de la messe, du Missale Romanum (editio typica tertia, 2008).

Pour chaque messe du propre du temps et du propre des saints : antienne d'ouverture, collecte, prière sur les offrandes,
antienne de communion, prière après la communion, prière sur le peuple.
Écrit : références publiques (référence biblique des antiennes, parties présentes) ; textes latins (privés).
Aussi les communs (dédicace, Vierge Marie, martyrs, pasteurs, docteurs, vierges, saints), lus page par page dans le PDF,
et, pour chaque saint, les communs que le Missel indique (« De Communi martyrum… (p. 915) »).
Usage : python3 -I propers.py missale.txt missale.pdf public.json private.json
"""
import json, os, re, subprocess, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from walk import load, walk

LABELS = {"Ant. ad introitum": "introitus", "Collecta": "collecta", "Super oblata": "super-oblata",
          "Ant. ad communionem": "communio", "Post communionem": "post-communionem", "Oratio super populum": "super-populum"}
ANT = {"introitus", "communio"}
# Triduum et Vigile pascale : la prière est annoncée par une rubrique, pas par un titre.
INLINE = {"dicit collectam, more solito.": "Collecta", "dicit orationem post Communionem:": "Post communionem",
          "dicit hanc orationem super populum:": "Oratio super populum"}
REF = re.compile(r"^(Cf\. )?([1-3] )?[A-Z][a-zæ]{0,7}\.? \d+(, ?[\d.;, a-z–-]+)?( [A-Z][a-z]{0,6} \d+[\d.;, a-z–-]*)*$")
STOP = re.compile(r"^(Dicitur|Non dicitur|Præfatio|Textus sine cantu|Adhiberi potest|Quando|Hæc Missa|Ad verba|Sequens|Ubi |Si |Deinde|Sacerdos|Postea|In Missa|Hodie|Hoc die|Omittitur|Pro |Loco|Ad libitum|Vel alia|Monitio|Benedictio)")
END = re.compile(r"(^|\. )(Per (Dóminum|Dominum|Christum)|Qui (vivit|tecum|vivis|regnas)|Dóminum nostrum)")

src, pdf, pub, priv = sys.argv[1:5]
L = load(src)
texts, refs = {}, {}
cur = None   # [clé, partie de jour, étiquette, lignes, référence, lettrine]
last = None  # dernière oraison fermée : [clé, partie de jour, étiquette], pour « Vel: » et « Pro papa: »
ORATIONS = {"collecta", "super-oblata", "post-communionem", "super-populum"}
def close():
    global cur, last
    if not cur: return
    if cur[2].split("-")[0] in ("collecta", "super", "post") and cur[3]: last = cur[:3]
    key, sub, part, lines, ref, drop = cur
    if drop and lines and lines[0][:1].islower(): lines[0] = drop + lines[0]
    if lines:
        t = texts.setdefault(key, {}).setdefault(sub, {}); r = refs.setdefault(key, {}).setdefault(sub, {})
        txt = "\n".join(lines)
        if base(part) in ANT and not ref and len(lines) > 1 and REF.match(lines[-1]): ref = lines.pop(); txt = "\n".join(lines)
        if part in ANT:
            t.setdefault(part, []).append(dict(ref=ref, text=txt) if ref else dict(text=txt))
            r.setdefault(part, []).append(ref or "")
        while lines and REF.match(lines[-1]): lines.pop()   # référence de l'antienne suivante, imprimée plus haut
        txt = "\n".join(lines)
        if part in ANT: pass
        elif part not in t:
            t[part] = txt; r.setdefault("parts", []).append(part)
    cur = None
def slug(x):
    x = unicodedata.normalize("NFD", x.lower()).replace("æ", "ae").replace("œ", "oe")
    return re.sub(r"[^a-z]+", "-", re.sub(r"[\u0300-\u036f]", "", x)).strip("-")
def base(part): return next(p for p in sorted(LABELS.values(), key=len, reverse=True) if part.startswith(p))

def read(stream):
  global cur
  for i, l, key, sub in stream:
    if cur and (key, sub) != (cur[0], cur[1]): close()
    if not key: continue
    # Autre oraison au choix (« Vel: »), ou oraison propre à un cas (« Pro papa: ») : même partie, autre nom.
    if (l in ("Vel:", "Vel") or re.fullmatch(r"Pro [a-z ]+:", l)) and (cur and base(cur[2]) in ORATIONS or not cur and last and last[:2] == [key, sub]):
        k = cur[:3] if cur else last; close(); b = base(k[2]); n = "vel" if l.startswith("Vel") else slug(l)
        name = f"{b}-{n}"; j = 2
        while name in texts.get(key, {}).get(sub, {}): name = f"{b}-{n}-{j}"; j += 1
        cur = [key, sub, name, [], None, None]; continue
    l = next((v for k, v in INLINE.items() if l.endswith(k)), l)
    if l == "Oratio" and key == "triduum/feria-6" and "collecta" not in texts.get(key, {}).get(sub, {}): l = "Collecta"
    if l in LABELS: close(); cur = [key, sub, LABELS[l], [], None, None]; continue
    if l == "Post sollemnitatem Epiphaniæ": close(); cur = [key, sub, "collecta-post-epiphaniam", [], None, None]; continue   # temps de Noël
    if not cur: continue
    if l == "Ante sollemnitatem Epiphaniæ": continue
    part, lines = cur[2], cur[3]
    if not l or re.fullmatch(r"\d{1,4}", l) or (l.upper() == l and len(l) > 3 and not REF.match(l)): continue   # page, titre courant
    if re.fullmatch(r"[A-ZÆŒ]", l): cur[5] = l; continue   # lettrine, imprimée à part
    if base(part) in ANT and l in ("Vel:", "Vel"):   # autre antienne au choix
        k = cur[:3]; close(); cur = [*k, [], None, None]; continue
    if part in ANT and not lines and not cur[4] and REF.match(l): cur[4] = l; continue
    if l in LABELS or STOP.match(l): close(); continue
    if l == "Orémus." and not lines: continue
    lines.append(l)
    if base(part) not in ANT and END.search(l): close()
  close()
# Propre du temps et des saints ; communs que le Missel indique pour chaque saint.
communia_ref = {}
def proper():
    pending = None
    for i, l, key, sub in walk(L):
        if key and key.startswith("sancti/") and l.startswith("De Communi"): pending = [key, l]
        elif pending and l and not re.match(r"(Collecta|Memoria|Ant\. ad|Ut in)", l) and not pending[1].rstrip().endswith((").", ")")): pending[1] += " " + l
        elif pending: communia_ref.setdefault(pending[0], pending[1]); pending = None
        yield i, l, key, sub
read(proper())

# Communs : le texte suivi page par page (le numéro de page du PDF est celui du livre).
COMMONS = {"DEDICATIONIS": "dedicationis", "BEATÆ": "beatae-mariae", "MARTYRUM": "martyrum", "PASTORUM": "pastorum",
           "DOCTORUM": "doctorum", "VIRGINUM": "virginum", "SANCTORUM": "sanctorum"}
FIRST, LAST = 891, 968
start_page = {}   # clé de formule → page où elle commence
def communes():
    raw = subprocess.run(["pdftotext", "-f", str(FIRST), "-l", str(LAST), pdf, "-"], capture_output=True, text=True, check=True).stdout
    raw = unicodedata.normalize("NFC", raw.replace("ı\u0301", "í").replace("ı", "i"))
    common = sec = sub = None; n = 0; key = None
    for p, page in enumerate(raw.split("\f")):
        for l in page.split("\n"):
            l = re.sub(r"^\d+\. (?=Super oblata$|Post communionem$|Collecta$|Ant\. ad )", "", l.strip())
            m = re.match(r"COMMUNE (\w+)", l)
            if m and COMMONS.get(m[1]) and COMMONS[m[1]] != common: common, sec, sub, n = COMMONS[m[1]], "0", None, 0; continue
            if not common: continue
            if m := re.fullmatch(r"(I|II|III|IV|V|VI)\. [A-Z«].*", l): sec, sub, n = str("I II III IV V VI".split().index(m[1]) + 1), None, 0; continue
            if m := re.fullmatch(r"([A-D])\. Pro .*", l): sub, n = m[1].lower(), 0; continue
            if re.fullmatch(r"\d{1,2}", l): n = int(l); continue
            if l in LABELS and LABELS[l] == "introitus" or (l == "Collecta" and n == 0):
                n = max(n, 1)
            k = "/".join(x for x in ("commune", common, sec, sub, str(max(n, 1))) if x)
            start_page.setdefault(k, FIRST + p) if l in LABELS else None
            yield 0, l, k, ""
read(communes())
# Communs de chaque saint : la formule à la page indiquée, et les autres formules de sa section.
communia = {}
for sk, rub in communia_ref.items():
    got = []
    for a, b in re.findall(r"pp?\. (\d+)(?:-(\d+))?", rub):
        a, b = int(a), int(b or a)
        inside = [k for k, pg in start_page.items() if a <= pg <= b] or [max((k for k, pg in start_page.items() if pg <= a), key=lambda k: start_page[k], default=None)]
        for k in filter(None, inside):
            sect = k.rsplit("/", 1)[0]
            got += [x for x in start_page if x.rsplit("/", 1)[0] == sect and x not in got]
    if got: communia[sk] = got
json.dump(dict(source="Missale Romanum, editio typica tertia emendata, 2008", masses=refs, communia=communia), open(pub, "w", encoding="utf8"), ensure_ascii=False, indent=2)
json.dump(texts, open(priv, "w", encoding="utf8"), ensure_ascii=False, indent=2)
n = sum(len(v) for v in texts.values())
miss = {p: sum(1 for k in texts for s in texts[k].values() if p not in s) for p in LABELS.values()}
print("messes", n, "jours", len(texts), "parties manquantes", miss, "communs", len([k for k in texts if k.startswith("commune/")]), "saints avec commun", len(communia), "/", len(communia_ref))
