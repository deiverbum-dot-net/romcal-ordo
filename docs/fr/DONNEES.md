# Format des données

## `lectionary.json`
Clé = numéro de l'Ordo Lectionum Missae (`"305"`, `"510bis"`). Valeur = liste de lectures :

| Champ | Sens |
|---|---|
| `slot` | `lectio-1`, `lectio-2`, `psalmus`, `alleluia`, `evangelium` ; `lectio-vt` / `lectio-nt` dans les listes au choix |
| `ref` | référence latine ; **psaumes numérotés comme la Vulgate** |
| `short` | forme brève |
| `alt` / `and` | « ou bien » / « et aussi » |
| `year` | I, II (féries) ou A, B, C |
| `sundayYear` | lecture réservée à une année dominicale |
| `item`, `step` | rang dans une liste ; étape d'une veillée |
| `verified: false` | non confirmée |

`lectionary.meta.json` : objet de la messe (`section`) , renvois (`see`) et alléluias pris dans un commun (`alleluiaFrom`). `mater-ecclesiae` n'est pas dans l'OLM 1981 (décret de 2018).

## `hours.json`
Clé latine → `{ volume, page, commune?, hours: { heure: [éléments] } }`.

| Clé | Exemple |
|---|---|
| propre du temps | `adventus/1/feria-2`, `per-annum/19/feria-3`, `pascha/1/dominica` |
| jours du mois | `adventus/12-17`, `nativitas/12-29` |
| saints | `sancti/4/08-11` (volume/mois-jour, `/2` s'il y en a un second) |
| communs | `commune/4/virginum`, `pastorum`, `doctorum`… |
| psautier | `psalterium/4/3/feria-3` (volume/semaine/jour) |
| complies, hymnes du temps | `completorium/…`, `tempus/…` |
| autres | `vigiliae/…`, `ordinarium/…`, `appendix/…`, `antiphonae-evangelicae/…`, `orationes-dominicales/…` |

Jours : `dominica`, `feria-2` (lundi) … `feria-6` (vendredi), `sabbatum` : c'est l'usage des livres latins. Pour changer : table `LDAY`.

Types : `antiphona`, `psalmus`, `canticum`, `lectio-prior`, `lectio-altera` (patristique), `lectio-brevis`, `responsorium`, `responsorium-breve`, `versus`, `antiphona-evangelica`, `preces`, `oratio`, `hymnus`, `evangelium`. `when` = condition (« pro-papa », « tempore-paschali »).

## `sanctoral.json`
Identifiant romcal → `mass`, `hours`, `vigil`, `proper` (lectures propres obligatoires, même à une mémoire).

## `hours.texts.json` (paquet privé)
Mêmes clés, même ordre, avec `text`, `title`. Les entrées `rubrica` en plus ne comptent pas dans l'index.

# Comment les références ont été vérifiées
- **OLM** : lecture automatique des scans, deux éditions comparées, croisées avec l'index biblique du livre, puis contrôle que chaque verset existe dans la Nova Vulgata. Les cas douteux et toutes les pages des n. 743–1026 ont été relus à l'œil.
- **Additions à l’OLM** (`olm-additiones.pdf`) : contrôlées par `tools/olm/check_additiones.py`.
- **Liturgia Horarum** : PDF avec texte, lu par programme ; contrôlé par comparaison des psautiers des quatre volumes et par les tests. **Elle n'a pas été relue page par page.**
- **Non couvert** : refrains des psaumes et versets d'alléluia donnés en texte seul ; 99 répons sans référence imprimée ; saints ajoutés après l'édition (leurs communs sont proposés).

# Choix faits par la bibliothèque
- Mémoires : psaumes et première lecture de la férie ; le reste du propre, puis du commun (`memorialSource: 'feria'` pour préférer la férie).
- 17–31 décembre et Carême : la mémoire devient une commémoration (`office.commemoratio`).
- Plusieurs communs possibles : le premier est pris, les autres sont dans `communia`.
- Variantes (`alt`, `when`) : toutes données quand le choix est libre.

# Choix et étiquettes
- `element.choice = { status, tag, group }` : `default` = proposé d'office, `option` = autre possibilité. Même `group` = même choix. `tag` : `pro-papa`, `vel`, `communis` (la forme sans condition)…
- `office.options` : autres communs permis (`commune:doctorum`) ou `feria` ; à passer à `officeOf(jour, option.options)`.
- **Règles** : 1) ce qui ne convient pas au temps ou au saint est écarté ; 2) la variante la plus précise passe en premier (`pro-papa` avant `pro-uno-pastore`) ; 3) s'il y a plusieurs communs, le premier imprimé est pris ; 4) « vel » reste une option.
- `withTexts` ôte « (T. P. allelúia) » hors du temps pascal.
- Le profil du saint vient des titres de romcal et des communs du livre (`profile.ts`). Si on ne sait pas (fondateur d'Église, personne mariée), la variante reste proposée.
