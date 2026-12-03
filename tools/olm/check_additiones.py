"""Compare olm-additiones.pdf (texte par `pdftotext -layout`) et lectionary.json : chaque référence du PDF doit s'y trouver.
Usage : check_additiones.py <additiones.txt> <lectionary.json>"""
import json, re, sys
d = json.load(open(sys.argv[2])); n = None; tot = bad = 0; seen = set()
norm = lambda r: re.sub(r"\s+", "", re.sub(r"^[Cc]f\.\s*", "", r).replace("Pt ", "Petr ")).rstrip(".,")
for l in open(sys.argv[1]):
    m = re.match(r"\s*(62|\d{3,4} (?:bis|ter))\b\s{2,}", l) or re.match(r"\s*(\d{3,4} bis) ", l)
    if m: n = m[1].replace(" ", ""); seen.add(n)
    m = re.match(r"\s*(?:LECTIO(?: [IV1]+)?|PS\. RESP\.|ALLELUIA|EVANG\.|vel:?|Vel:|[12]\.|Ps 117|Cf\. Ps|1 Petr 1)?\s*(?:vel )?((?:[Cc]f\. )?(?:[12] )?[A-Z][a-z]+ \d+ ?, ?\d[^:«“;n\[]*(?:; \d+, [\da-z.\- ]+)?)", l) or None
    if not m or not n or "R/." in l or "OLM" in l or "Veni" in l: continue
    r = m[1].split(" cf")[0]; tot += 1
    if norm(r) not in {norm(e["ref"]) for e in d[n]}: bad += 1; print("absent", n, r)
print("formulaires", len(seen), "références", tot, "absentes", bad)
print("manquants", [x for x in seen if x not in d])
