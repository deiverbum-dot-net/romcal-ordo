"""Prières propres de la messe, du Missale Romanum (editio typica tertia, 2008).

Pour chaque messe du propre du temps et du propre des saints : antienne d'ouverture, collecte, prière sur les offrandes,
antienne de communion, prière après la communion, prière sur le peuple.
Écrit : références publiques (référence biblique des antiennes, parties présentes) ; textes latins (privés).
Usage : python3 -I propers.py missale.txt public.json private.json
"""
import json, os, re, sys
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

src, pub, priv = sys.argv[1:4]
L = load(src)
texts, refs = {}, {}
cur = None   # (clé, partie, étiquette, liste de lignes, référence)
def close():
    global cur
    if not cur: return
    key, sub, part, lines, ref, drop = cur
    if drop and lines and lines[0][:1].islower(): lines[0] = drop + lines[0]
    if lines:
        t = texts.setdefault(key, {}).setdefault(sub, {}); r = refs.setdefault(key, {}).setdefault(sub, {})
        txt = "\n".join(lines)
        if part in ANT and not ref and len(lines) > 1 and REF.match(lines[-1]): ref = lines.pop(); txt = "\n".join(lines)
        if part in ANT:
            t.setdefault(part, []).append(dict(ref=ref, text=txt) if ref else dict(text=txt))
            r.setdefault(part, []).append(ref or "")
        while lines and REF.match(lines[-1]): lines.pop()   # référence de l'antienne suivante, imprimée plus haut
        txt = "\n".join(lines)
        if part in ANT: pass
        elif part not in t:
            t[part] = txt; r.setdefault("parts", []).append(part)
    cur = None
for i, l, key, sub in walk(L):
    if cur and (key, sub) != (cur[0], cur[1]): close()
    if not key: continue
    l = next((v for k, v in INLINE.items() if l.endswith(k)), l)
    if l == "Oratio" and key == "triduum/feria-6" and "collecta" not in texts.get(key, {}).get(sub, {}): l = "Collecta"
    if l in LABELS: close(); cur = [key, sub, LABELS[l], [], None, None]; continue
    if l == "Post sollemnitatem Epiphaniæ": close(); cur = [key, sub, "collecta-post-epiphaniam", [], None, None]; continue   # temps de Noël
    if not cur: continue
    if l == "Ante sollemnitatem Epiphaniæ": continue
    part, lines = cur[2], cur[3]
    if not l or re.fullmatch(r"\d{1,4}", l) or (l.upper() == l and len(l) > 3 and not REF.match(l)): continue   # page, titre courant
    if re.fullmatch(r"[A-ZÆŒ]", l): cur[5] = l; continue   # lettrine, imprimée à part
    if part in ANT and l in ("Vel:", "Vel"):   # autre antienne au choix
        k = cur[:3]; close(); cur = [*k, [], None, None]; continue
    if part in ANT and not lines and not cur[4] and REF.match(l): cur[4] = l; continue
    if l in LABELS or STOP.match(l): close(); continue
    if l == "Orémus." and not lines: continue
    lines.append(l)
    if part not in ANT and END.search(l): close()
close()
json.dump(dict(source="Missale Romanum, editio typica tertia emendata, 2008", masses=refs), open(pub, "w", encoding="utf8"), ensure_ascii=False, indent=2)
json.dump(texts, open(priv, "w", encoding="utf8"), ensure_ascii=False, indent=2)
n = sum(len(v) for v in texts.values())
miss = {p: sum(1 for k in texts for s in texts[k].values() if p not in s) for p in LABELS.values()}
print("messes", n, "jours", len(texts), "parties manquantes", miss)
