# Reconstruire les données

Il faut Python 3 (`pymupdf`) et vos PDF. `$W` = un dossier de travail.

```sh
# Lectionnaire (à partir de la lecture déjà faite et des corrections)
python3 -I tools/olm/build_lectionary.py data-src/olm.auto.json data-src/olm.corrections.txt \
  data-src/olm.index-check.json <nova-vulgata.txt> packages/ordo/data/lectionary.json
# Liturgie des Heures
python3 -I tools/lh/extract_lines.py <liturgia-horarum.pdf> $W/lh.jsonl
python3 -I tools/lh/parse_offices.py $W/lh.jsonl $P/data-src/offices.local.json
python3 -I tools/lh/build_lh.py $P/data-src/offices.local.json packages/ordo/data/hours.json $P/packages/ordo-texts/data/hours.texts.json $P/corpus/bodies.la.json
# Préfaces (Missale Romanum 2008 : https://archive.org/details/missale-romanum-2008)
pdftotext <missale-romanum.pdf> $W/mr.txt
python3 -I tools/missal/prefaces.py $W/mr.txt packages/ordo/data/prefaces.json $P/packages/ordo-texts/data/prefaces.la.json
python3 -I tools/missal/propers.py $W/mr.txt <missale-romanum.pdf> packages/ordo/data/propers.json $P/packages/ordo-texts/data/propers.la.json
# Inventaire des consignes
python3 -I tools/lh/rubrics_report.py $P/packages/ordo-texts/data/hours.texts.json packages/ordo/data/rubrics.json docs/RUBRICS.md
# Code et tests
npm install && npm run build
ROMCAL_PATH=<romcal>/rites/roman1969/dist npm test
```
Pour corriger une lecture : ajouter une ligne à `data-src/olm.corrections.txt` (ex. `494 L1II = Philem 1, 7-20`), puis relancer.
`sanctoral.json` vient de `data-src/sanctorale.txt` ; les champs `proper` et `massSee` y sont ajoutés à la main.

`P` = dossier privé `../romcal-ordo-private`. Ensuite : `tools/public/build_public.py` (index publics), puis dans le dossier privé `tools/build_corpus.py` et `tools/parse_en.py` + `tools/merge_en.py` (anglais). Ne pas oublier `tsc`.
