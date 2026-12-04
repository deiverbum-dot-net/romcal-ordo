"""Parcours du Missale Romanum (texte de pdftotext, sans -layout).

walk(L) donne, pour chaque ligne du propre du temps et du propre des saints :
(numéro de ligne, ligne, clé de la messe, partie). La clé est celle de l'office (« adventus/1/dominica »,
« sancti/12-03 ») ; la partie distingue les messes d'un même jour (« in-vigilia », « in-nocte »…).
"""
import re, unicodedata

def load(src):
    raw = unicodedata.normalize("NFC", open(src, encoding="utf8").read().replace("ı́", "í").replace("ı", "i"))
    L = [l.strip() for l in raw.split("\n")]
    return [re.sub(r"^\d+\. (?=Præfatio|Super oblata$|Post communionem$|Collecta$|Ant\. ad |Oratio$|Oratio super populum$)", "", l) for l in L]   # « 24. Præfatio: … » : numéro de rubrique

MONTH = {m: k + 1 for k, m in enumerate("ianuarii februarii martii aprilis maii iunii iulii augusti septembris octobris novembris decembris".split())}
ROM = {r: k + 1 for k, r in enumerate("I II III IV V VI VII".split())}
DAYS = {"Feria secunda": "feria-2", "Feria tertia": "feria-3", "Feria quarta": "feria-4", "Feria quinta": "feria-5", "Feria sexta": "feria-6", "Sabbato": "sabbatum"}
SPECIAL = {
    "S. FAMILIÆ IESU, MARIÆ ET IOSEPH": "nativitas/sancta-familia", "DOMINICA II POST NATIVITATEM": "nativitas/dominica-2",
    "IN FERIIS TEMPORIS NATIVITATIS": "nativitas/feria", "IN BAPTISMATE DOMINI": "epiphania/baptisma-domini",
    "FERIA QUARTA CINERUM": "quadragesima/cineres/feria-4", "Feria quinta post Cineres": "quadragesima/cineres/feria-5",
    "Feria sexta post Cineres": "quadragesima/cineres/feria-6", "Sabbato post Cineres": "quadragesima/cineres/sabbatum",
    "DOMINICA IN PALMIS": "quadragesima/hebdomada-sancta/dominica",
    "FERIA II HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-2", "FERIA III HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-3",
    "FERIA IV HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-4", "FERIA V HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-5",
    "FERIA V IN CENA DOMINI": "triduum/feria-5", "FERIA VI IN PASSIONE DOMINI": "triduum/feria-6", "SABBATO SANCTO": "triduum/sabbatum",
    "MISSA IN CENA DOMINI": "triduum/feria-5", "FERIA VI HEBDOMADÆ SANCTÆ": "triduum/feria-6",
    "DOMINICA PASCHÆ": "pascha/1/dominica", "DOMINICA RESURRECTIONIS": "pascha/1/dominica", "IN ASCENSIONE DOMINI": "pascha/ascensio", "DOMINICA PENTECOSTES": "pascha/pentecostes",
    "SANCTISSIMÆ TRINITATIS": "per-annum/trinitas", "SANCTISSIMI CORPORIS": "per-annum/corpus-christi",
    "SACRATISSIMI CORDIS IESU": "per-annum/cor-iesu", "UNIVERSORUM REGIS": "per-annum/34/dominica",
}
SUB = re.compile(r"^(?:Ad Missam|AD MISSAM)( in [A-Za-zæ]+| matutinam| vespertinam| chrismatis)$|^MISSA (CHRISMATIS)$")

def roman(r):
    v = dict(I=1, V=5, X=10, L=50); n = 0
    for a, b in zip(r, r[1:] + " "): n += -v[a] if b != " " and v[b] > v[a] else v[a]
    return n
def slug(x):
    x = unicodedata.normalize("NFD", x.lower()).replace("æ", "ae").replace("œ", "oe")
    return re.sub(r"[^a-z]+", "-", re.sub(r"[̀-ͯ]", "", x)).strip("-")

def walk(L):
    key, sub, season, sanctoral, seen = None, "", None, False, set()
    def go(k):
        """Nouvelle messe ; un titre déjà vu est le titre courant d'une page : on l'ignore."""
        nonlocal key, sub
        if k == key or k in seen: return
        key, sub = k, ""; seen.add(k)
    start = next(i for i, l in enumerate(L) if l == "PROPRIUM DE TEMPORE" and i > 1000)
    # Le supplément (saints inscrits récemment) suit les appendices : on le lit à la fin, comme le propre des saints.
    supp = next((i for i, l in enumerate(L) if l == "NUPER INSERTÆ" and L[i - 1] == "CELEBRATIONES IN CALENDARIUM GENERALE"), None)
    paused = False
    week = None   # dernière clé de semaine, pour les fériés qui suivent l'Ascension
    for i in range(start, len(L)):
        l = L[i]
        if i == supp: sanctoral, key, seen, paused = True, None, set(), False
        if paused: continue
        if supp and i > supp and l == "PRÆPARATIO AD MISSAM": return
        if key and re.match(r"pascha/\d/", key): week = key
        if l == "ORDO MISSÆ" and not sanctoral: key = None
        elif l == "PROPRIUM DE SANCTIS" and i > start + 1000 and not sanctoral: sanctoral, key = True, None
        elif sanctoral and l.startswith("COMMUNE DEDICATIONIS") and (not supp or i < supp):
            if not supp: return
            paused = True; continue
        elif l.startswith("TEMPUS "): season = l; key = None if "PER ANNUM" in l else key
        elif m := re.fullmatch(r"DOMINICA (I|II|III|IV|V|VI|VII) (ADVENTUS|IN QUADRAGESIMA|PASCHÆ)", l):
            go({"ADVENTUS": "adventus", "IN QUADRAGESIMA": "quadragesima", "PASCHÆ": "pascha"}[m[2]] + f"/{ROM[m[1]]}/dominica")
        elif not sanctoral and (m := re.fullmatch(r"DOMINICA ([IVXL]+) « PER ANNUM »|HEBDOMADA (I) « PER ANNUM »", l)):
            go(f"per-annum/{roman(m[1] or m[2])}/dominica")
        elif l in DAYS and key and not sanctoral and re.match(r"(adventus|quadragesima|pascha)/\d|nativitas/feria", key):
            go(re.sub(r"[^/]+$", DAYS[l], key))
        elif l in DAYS and key == "pascha/ascensio" and week: go(re.sub(r"[^/]+$", DAYS[l], week))
        elif (m := re.fullmatch(r"Die (\d+) (\w+)", l)) and m[2] in MONTH:
            md = f"{MONTH[m[2]]:02d}-{int(m[1]):02d}"
            if sanctoral: k = f"sancti/{md}"
            elif md == "01-06": k = "epiphania/sollemnitas"
            elif md == "01-01": k = "nativitas/01-01/2"
            elif md >= "12-25" or md[:2] == "01": k = f"nativitas/{md}"
            else: k = f"adventus/{md}"
            go(k)
        elif l in SPECIAL and not sanctoral: go(SPECIAL[l])
        elif m := re.fullmatch(r"(FERIA (II|III|IV|V|VI)|SABBATO) INFRA OCTAVAM PASCHÆ", l):
            go("pascha/1/" + ("sabbatum" if m[1] == "SABBATO" else f"feria-{ROM[m[2]]}"))
        elif key and (m := SUB.match(l)): sub = slug(m[1] or m[2])
        elif l == "VIGILIA PASCHALIS" and key == "pascha/1/dominica" and sub != "in-die": sub = "in-vigilia"
        yield i, l, key, sub
