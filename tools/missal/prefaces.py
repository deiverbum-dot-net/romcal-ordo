"""Préfaces du Missale Romanum (editio typica tertia, 2008).

Lit le texte du Missel (pdftotext, sans -layout) et écrit :
- la liste des préfaces (identifiant, titre latin, page) et, pour chaque messe, les préfaces prévues : données publiques ;
- le texte latin de chaque préface : données privées.

Usage : python3 -I prefaces.py missale.txt public.json private.json
"""
import json, re, sys, unicodedata

# Index des préfaces du Missel (p. 1297-1300) : identifiant, titre, page.
INDEX = [
    ("adventus-1", "De duobus adventibus Christi", 518), ("adventus-2", "De duplici exspectatione Christi", 519),
    ("nativitas-1", "De Christo luce", 520), ("nativitas-2", "De restauratione universa in Incarnatione", 521),
    ("nativitas-3", "De commercio in Incarnatione Verbi", 522), ("epiphania", "De Christo lumine gentium", 523),
    ("quadragesima-1", "De spiritali significatione Quadragesimæ", 524), ("quadragesima-2", "De spiritali pænitentia", 525),
    ("quadragesima-3", "De fructibus abstinentiæ", 526), ("quadragesima-4", "De fructibus ieiunii", 527),
    ("quadragesima-dominica-1", "De tentatione Domini", 206), ("quadragesima-dominica-2", "De transfiguratione Domini", 218),
    ("quadragesima-dominica-3", "De Samaritana", 228), ("quadragesima-dominica-4", "De cæco nato", 241),
    ("quadragesima-dominica-5", "De Lazaro", 255),
    ("passio-1", "De virtute Crucis", 528), ("passio-2", "De victoria Passionis", 529), ("passio-palmis", "De Dominica Passione", 282),
    ("paschalis-1", "De mysterio paschali", 530), ("paschalis-2", "De vita nova in Christo", 531),
    ("paschalis-3", "De Christo vivente et semper interpellante pro nobis", 532),
    ("paschalis-4", "De restauratione universi per mysterium paschale", 533), ("paschalis-5", "De Christo sacerdote et victima", 534),
    ("ascensio-1", "De mysterio Ascensionis", 535), ("ascensio-2", "De mysterio Ascensionis", 536),
    ("pentecostes", "De Dominica Pentecostes", 445),
    ("dominicae-per-annum-1", "De mysterio paschali et de populo Dei", 537), ("dominicae-per-annum-2", "De mysterio salutis", 538),
    ("dominicae-per-annum-3", "De salvatione hominis per hominem", 539), ("dominicae-per-annum-4", "De historia salutis", 540),
    ("dominicae-per-annum-5", "De creatione", 541), ("dominicae-per-annum-6", "De pignore æterni Paschatis", 542),
    ("dominicae-per-annum-7", "De salute per obœdientiam Christi", 543),
    ("dominicae-per-annum-8", "De Ecclesia adunata ex unitate Trinitatis", 544),
    ("communis-1", "De universali restauratione in Christo", 557), ("communis-2", "De salute per Christum", 558),
    ("communis-3", "Laudes Deo pro creatione et reformatione hominis", 559), ("communis-4", "De laude, dono Dei", 560),
    ("communis-5", "Proclamatio mysterii Christi", 561), ("communis-6", "De mysterio salutis in Christo", 562),
    ("trinitas", "De Ss.ma Trinitate", 486), ("incarnatio", "De mysterio Incarnationis", 739),
    ("baptisma", "De Baptismate Domini", 191), ("cor-iesu", "De sacratissimo Corde Iesu", 493),
    ("crux", "De victoria Crucis gloriosæ", 827),
    ("eucharistia-1", "De sacrificio et de sacramento Christi", 545), ("eucharistia-2", "De fructibus Sanctissimæ Eucharistiæ", 546),
    ("praesentatio", "De mysterio Præsentationis Domini", 722), ("christus-rex", "De D. N. Iesu Christo universorum Rege", 497),
    ("transfiguratio", "De mysterio Transfigurationis", 800),
    ("dedicatio-1", "De mysterio templi Dei, quod est Ecclesia", 892),
    ("dedicatio-2", "De mysterio Ecclesiæ, quæ est sponsa Christi templumque Spiritus", 896),
    ("spiritus-sanctus-1", "De missione Spiritus a Domino in Ecclesiam", 1168), ("spiritus-sanctus-2", "De actione Spiritus in Ecclesia", 1170),
    ("maria-1", "De maternitate B. Mariæ V.", 547), ("maria-2", "Ecclesia, verbis Mariæ, laudes Deo persolvit", 548),
    ("maria-immaculata", "De mysterio Mariæ et Ecclesiæ", 879), ("maria-assumpta", "De gloria Mariæ assumptæ", 810),
    ("maria-mater-ecclesiae", "De Maria, forma et matre Ecclesiæ", 1173),
    ("angeli", "De gloria Dei per Angelos", 838), ("praecursor", "De missione Præcursoris", 773),
    ("ioseph", "De missione S. Ioseph", 734), ("petrus-paulus", "De duplici missione Petri et Pauli in Ecclesia", 780),
    ("apostoli-1", "De Apostolis pastoribus populi Dei", 549), ("apostoli-2", "De apostolico fundamento et testimonio", 550),
    ("sancti-1", "De gloria Sanctorum", 551), ("sancti-2", "De actione Sanctorum", 552),
    ("omnes-sancti", "De gloria matris nostræ Ierusalem", 856),
    ("martyres-1", "De signo et exemplo martyrii", 553), ("martyres-2", "De mirabilibus Dei in martyrum victoria", 554),
    ("pastores", "De præsentia sanctorum pastorum in Ecclesia", 555), ("virgines", "De signo vitæ consecratæ", 556),
    ("chrisma", "De sacerdotio Christi et de ministerio sacerdotum", 293),
    ("defuncti-1", "De spe resurrectionis in Christo", 563), ("defuncti-2", "Christus mortuus est pro vita nostra", 564),
    ("defuncti-3", "Christus, salus et vita", 565), ("defuncti-4", "De vita terrena ad gloriam cælestem", 566),
    ("defuncti-5", "De resurrectione nostra per victoriam Christi", 567),
]
BY_PAGE = {p: i for i, _, p in INDEX}

src, pub, priv = sys.argv[1:4]
raw = unicodedata.normalize("NFC", open(src, encoding="utf8").read().replace("ı́", "í").replace("ı", "i"))
L = [l.strip() for l in raw.split("\n")]
L = [re.sub(r"^\d+\. (?=Præfatio)", "", l) for l in L]   # « 24. Præfatio: … » : numéro de rubrique

# Numéro de page de chaque ligne : les numéros imprimés en haut de page, qui se suivent.
page, pages, cur = [], set(), 0
for i, l in enumerate(L):
    if re.fullmatch(r"\d{1,4}", l) and 0 < int(l) - cur <= 3: cur = int(l); pages.add(i)
    page.append(cur)
def running(i): return i - 1 in pages or i + 1 in pages   # titre courant, collé au numéro de page

# 1. Textes : on cherche le titre de la préface, puis le texte entre le dialogue (« C. Dignum et iustum est. ») et le Sanctus.
ALT = {  # autres titres imprimés au-dessus du texte
    "trinitas": ["De mysterio Sanctissimæ Trinitatis"], "cor-iesu": ["De immensa caritate Christi"],
    "christus-rex": ["De Christo universorum Rege"], "passio-palmis": ["De dominica Passione"], "pentecostes": ["De mysterio Pentecostes"], "spiritus-sanctus-1": ["Præfatio I de Spiritu Sancto: De missione Spiritus"], "spiritus-sanctus-2": ["Præfatio II de Spiritu Sancto: De actione Spiritus"], "crux": ["De victoria crucis gloriosæ"],
    "chrisma": ["De Sacerdotio Christi et de ministerio sacerdotum"], "maria-2": ["PRÆFATIO II DE BEATA MARIA VIRGINE"],
    "maria-1": ["De Maternitate beatæ Mariæ Virginis"], "communis-3": ["PRÆFATIO COMMUNIS III"], "communis-5": ["PRÆFATIO COMMUNIS V"],
    "defuncti-2": ["PRÆFATIO II DE DEFUNCTIS"], "defuncti-3": ["PRÆFATIO III DE DEFUNCTIS"], "ioseph": ["De missione sancti Ioseph"],
    "pastores": ["De præsentia sanctorum Pastorum in Ecclesia"], "virgines": ["De signo vitæ Deo consecratæ"],
    "martyres-2": ["De mirabilibus Dei in Martyrum victoria"], "ascensio-2": ["PRÆFATIO II DE ASCENSIONE DOMINI"],
    "ascensio-1": ["PRÆFATIO I DE ASCENSIONE DOMINI"], "eucharistia-2": ["PRÆFATIO II DE SS.MA EUCHARISTIA"],
}
def norm(x): return re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", x.lower()).replace("æ", "ae").replace("œ", "oe"))
heads = {}
for i, l in enumerate(L):
    if l.startswith(("Præfatio", "PRÆFATIO", "De ", "Ecclesia,", "Laudes Deo", "Proclamatio", "Christus")): heads.setdefault(norm(re.sub(r"^Præfatio: ", "", l))[:28], []).append(i)
texts, where = {}, {}
for pid, title, _ in INDEX:
    for t in ALT.get(pid, []) + [title]:
        for i in heads.get(norm(t)[:28], []):
            j = next((k for k in range(i, min(i + 70, len(L))) if L[k] == "C. Dignum et iustum est."), None)
            if j is None or j in where.values(): continue
            out, k = [], j + 1
            while k < len(L) and not L[k].startswith("Sanctus, Sanctus") and k - j < 80:
                x = L[k]; k += 1
                if not x or re.fullmatch(r"\d{1,4}|[DC]\.|Tonus \w+", x) or (x.upper() == x and len(x) > 3): continue
                out.append(x)
            if out: texts[pid] = "\n".join(out); where[pid] = j; break
        if pid in texts: break

# 2. Préfaces de chaque messe.
MONTH = {m: k + 1 for k, m in enumerate("ianuarii februarii martii aprilis maii iunii iulii augusti septembris octobris novembris decembris".split())}
ROM = {r: k + 1 for k, r in enumerate("I II III IV V VI VII".split())}
DAYS = {"Feria secunda": "feria-2", "Feria tertia": "feria-3", "Feria quarta": "feria-4", "Feria quinta": "feria-5", "Feria sexta": "feria-6", "Sabbato": "sabbatum"}
def ids_of(rub, i):
    got = []
    for a, b in re.findall(r"pp?\. (\d+)(?:-(\d+))?", rub):
        got += [x for x, _, p in INDEX if int(a) <= p <= int(b or a)]
    if not got and rub.startswith("Præfatio"):   # préface propre, imprimée dans la messe : on la reconnaît à son titre
        n = norm(re.sub(r"^Præfatio[^:]*: ", "", rub))[:28]
        got = [pid for pid, t, _ in INDEX if any(norm(re.sub(r"^Præfatio[^:]*: ", "", x))[:28] == n for x in ALT.get(pid, []) + [t])][:1]
    return list(dict.fromkeys(got))
masses, key, season, week, sanctoral, seen = {}, None, None, 0, False, set()
def go(k):
    """Nouvelle messe ; un titre déjà vu est un titre courant de page (sauf les jours de semaine, qui se répètent chaque semaine)."""
    global key
    if k in seen and k != key: return
    key = k; seen.add(k)
start = next(i for i, l in enumerate(L) if l == "PROPRIUM DE TEMPORE" and i > 1000)
for i in range(start, len(L)):
    l = L[i]
    if l in ("ORDO MISSÆ",) and not sanctoral: key = None; continue
    if l == "PROPRIUM DE SANCTIS" and i > start + 1000 and not sanctoral: sanctoral = True; key = None; continue
    if sanctoral and l.startswith("COMMUNE DEDICATIONIS"): break
    if l.startswith("TEMPUS "): season = l; continue
    m = re.fullmatch(r"DOMINICA (I|II|III|IV|V|VI|VII) (ADVENTUS|IN QUADRAGESIMA|PASCHÆ)", l)
    if m: week = ROM[m[1]]; go({"ADVENTUS": "adventus", "IN QUADRAGESIMA": "quadragesima", "PASCHÆ": "pascha"}[m[2]] + f"/{week}/dominica"); continue
    if l in DAYS and season and key and not sanctoral and re.match(r"(adventus|quadragesima|pascha)/\d", key):
        go(re.sub(r"[^/]+$", DAYS[l], key)); continue
    m = re.fullmatch(r"Die (\d+) (\w+)", l)
    if m and m[2] in MONTH:
        md = f"{MONTH[m[2]]:02d}-{int(m[1]):02d}"
        key = f"sancti/{md}" if sanctoral else {"12": "adventus", "01": "nativitas"}.get(md[:2], "nativitas") + f"/{md}"
        if md == "12-25" or (md >= "12-26" and not sanctoral): key = f"nativitas/{md}"
        if md == "01-06" and not sanctoral: key = "epiphania/sollemnitas"
        if md == "01-01" and not sanctoral: key = "nativitas/01-01/2"
        continue
    special = {"S. FAMILIÆ IESU, MARIÆ ET IOSEPH": "nativitas/sancta-familia", "DOMINICA II POST NATIVITATEM": "nativitas/dominica-2",
               "IN BAPTISMATE DOMINI": "epiphania/baptisma-domini", "FERIA QUARTA CINERUM": "quadragesima/cineres/feria-4",
               "Feria quinta post Cineres": "quadragesima/cineres/feria-5", "Feria sexta post Cineres": "quadragesima/cineres/feria-6",
               "Sabbato post Cineres": "quadragesima/cineres/sabbatum", "DOMINICA IN PALMIS": "quadragesima/hebdomada-sancta/dominica",
               "FERIA II HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-2", "FERIA III HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-3",
               "FERIA IV HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-4", "FERIA V HEBDOMADÆ SANCTÆ": "quadragesima/hebdomada-sancta/feria-5",
               "FERIA V IN CENA DOMINI": "triduum/feria-5", "FERIA VI IN PASSIONE DOMINI": "triduum/feria-6", "SABBATO SANCTO": "triduum/sabbatum",
               "DOMINICA PASCHÆ": "pascha/1/dominica", "IN ASCENSIONE DOMINI": "pascha/ascensio", "DOMINICA PENTECOSTES": "pascha/pentecostes",
               "SANCTISSIMÆ TRINITATIS": "per-annum/trinitas", "SANCTISSIMI CORPORIS": "per-annum/corpus-christi",
               "SACRATISSIMI CORDIS IESU": "per-annum/cor-iesu", "UNIVERSORUM REGIS": "per-annum/34/dominica",
               "IN FERIIS TEMPORIS NATIVITATIS": None, "TEMPUS « PER ANNUM »": None}
    if l in special and not sanctoral:
        if special[l] is None: key = None
        else: go(special[l])
        continue
    m = re.fullmatch(r"(FERIA (II|III|IV|V|VI)|SABBATO) INFRA OCTAVAM PASCHÆ", l)
    if m: go("pascha/1/" + ("sabbatum" if m[1] == "SABBATO" else f"feria-{ROM[m[2]]}")); continue
    if key and re.match(r"(Textus sine cantu: )?Præfatio", l):
        rub = re.sub(r"^Textus sine cantu: ", "", l)
        if not rub.endswith(".") and i + 1 < len(L) and L[i + 1][:1].islower(): rub += " " + L[i + 1]
        got = ids_of(rub, i)
        if got: masses.setdefault(key, []); masses[key] += [g for g in got if g not in masses[key]]
# Ferias du temps de Noël : préface de Noël avant l'Épiphanie, de l'Épiphanie (ou de Noël) après.
json.dump(dict(source="Missale Romanum, editio typica tertia emendata, 2008", prefaces={i: dict(title=t, page=p) for i, t, p in INDEX}, masses=masses),
          open(pub, "w", encoding="utf8"), ensure_ascii=False, indent=2)
json.dump(texts, open(priv, "w", encoding="utf8"), ensure_ascii=False, indent=2)
print("prefaces", len(INDEX), "texts", len(texts), "missing", [i for i, _, _ in INDEX if i not in texts], "masses", len(masses))
