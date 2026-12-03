"""Sections des n. 743-1026 de l'OLM (et des communs 700-742) : objet de la messe et nature de chaque liste.
Les titres OCR étant abîmés, la nature est déduite de motifs tolérants, puis contrôlée par le livre biblique."""
import re
SECTIONS = """743-755 initiatio-christiana|756-760 baptisma-parvulorum|761-763 admissio-in-plenam-communionem|764-768 confirmatio|769-769 prima-communio|770-774 ordines-sacri|775-779 admissio-candidatorum|780-784 lectoratus|785-789 acolythatus|790-795 unctio-infirmorum|796-800 viaticum|801-805 matrimonium|806-810 benedictio-abbatis|811-815 consecratio-virginum-et-professio-religiosa|816-816 dedicatio-ecclesiae|817-822 dedicatio-altaris|823-826 benedictio-calicis|827-831 pro-ecclesia|832-832 pro-papa|833-837 pro-eligendo-papa|838-842 pro-concilio|843-847 pro-sacerdotibus|848-851 pro-ministris|852-856 pro-religiosis|857-861 pro-vocationibus|862-866 pro-laicis|867-871 pro-unitate|872-876 pro-evangelizatione|877-881 pro-persecutis|882-886 pro-patria|887-891 pro-pace|892-896 pro-reconciliatione|897-901 tempore-belli|902-906 initio-anni|907-911 pro-labore|912-916 pro-agris|917-921 post-collectos-fructus|922-926 tempore-famis|927-931 pro-profugis|932-932 pro-captivis|933-937 pro-infirmis|938-942 in-quacumque-necessitate|943-947 pro-gratiis-agendis|948-952 pro-remissione-peccatorum|953-956 pro-caritate-et-concordia|957-957 pro-familia|958-962 pro-affligentibus|963-967 pro-bona-morte|968-968 de-trinitate|969-975 de-cruce|976-981 de-eucharistia|982-982 de-christo-sacerdote|983-988 de-nomine-iesu|989-994 de-sanguine-christi|995-1000 de-corde-iesu|1001-1001 de-spiritu-sancto|1002-1002 de-beata-maria|1003-1003 de-angelis|1004-1004 de-sancto-ioseph|1005-1005 de-apostolis|1006-1006 de-petro-et-paulo|1007-1007 de-petro|1008-1008 de-paulo|1009-1009 de-uno-apostolo|1010-1010 de-omnibus-sanctis|1011-1016 defunctorum|1017-1022 exsequiae-parvuli-baptizati|1023-1026 exsequiae-parvuli-non-baptizati"""
SECT = [(int(a), int(b), t) for a, b, t in re.findall(r"(\d+)-(\d+) ([\w-]+)", SECTIONS)]
SEE = {"744": ["22", "23", "24"], "745": ["28"], "746": ["31"], "747": ["34"], "750": ["41"], "769": ["751", "752", "753", "754", "755", "976", "977", "978", "979", "980", "981"], "832": ["535", "591"], "957": ["17"], "968": ["164", "165", "166"], "1001": ["63", "764", "765", "766", "767", "768"], "1003": ["647", "650"], "1004": ["543", "559"], "1005": ["666"], "1006": ["679"], "1007": ["535"], "1008": ["519"], "1009": ["666"], "1010": ["667"]}
GOSPEL = {"Mt", "Mc", "Lc", "Io"}
NT = GOSPEL | {"Act", "Rom", "1 Cor", "2 Cor", "Gal", "Eph", "Phil", "Col", "1 Thess", "2 Thess", "1 Tim", "2 Tim", "Tit", "Philm", "Hebr", "Iac", "1 Petr", "2 Petr", "1 Io", "2 Io", "3 Io", "Iudae", "Ap"}
def section(n): return next((t for a, b, t in SECT if a <= n <= b), None)
ALLELUIA = {163, 192, 211, 218, 223, 303, 304, 509, 705, 711, 717, 723, 729, 735, 741}
def nature(head, refs, num=0):
    if num in ALLELUIA: return "alleluia"
    if num in (709, 935, 985): return "psalmus"
    h = re.split("¶", head or "")[0]; books = [re.sub(r" \d+[AB]?, .*", "", r) for r in refs]
    if re.search(r"ALL?EL|ANTE", h, re.I): return "alleluia"
    if sum(b == "Ps" for b in books) * 2 > len(books): return "psalmus"
    if re.search(r"VANG", h, re.I) or books and all(b in GOSPEL for b in books): return "evangelium"
    if books and not any(b in GOSPEL for b in books):
        k = sum(b in NT for b in books)
        return "lectio-nt" if k * 2 > len(books) else "lectio-vt"
    return None

# Additions de 2008 et après (olm-additiones.pdf)
SEE["968bis"] = [str(n) for n in range(989, 1001)]
SEE["1003bis"] = ["586", "587", "634"]
SECTION_OF = {"968bis": "de-misericordia-dei", "1002bis": "de-maria-regina-apostolorum", "1003bis": "de-ioanne-baptista"}
# Alléluias sans référence biblique, désignés par un numéro des communs
ALLELUIA_FROM = {"529bis": ("735", 2), "563bis": ("711", 5), "617bis": ("735", 3), "683ter": ("717", 6)}
