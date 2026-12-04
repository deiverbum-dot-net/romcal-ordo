# Data format

All files are in `packages/ordo/data`.

| File | Key → value |
|---|---|
| `lectionary.json` | number in the *Ordo Lectionum Missae* → readings (`slot`, `ref`, `short`, `alt`, `year`…) |
| `lectionary.meta.json` | number → what the Mass is for, links |
| `hours.json` | Latin key → `{ volume, page, hours }` |
| `sanctoral.json` | romcal id → its Mass and office |
| `hymns.json` | id → `incipit`, `uses`, `stanzas`, `doxology`, `variableStanzas` |
| `patristic.json` | id → `author`, `source`, `incipit`, `uses` |
| `prefaces.json` | `prefaces`: id → title and page in the *Missale Romanum* (2008), and `pageFr` in the French Missal (2021); `masses`: office key → prefaces printed for that Mass |
| `propers.json` | `masses`: office key → Mass of the day (`""`, `in-nocte`…) → prayers present (`parts`) and Bible references of the antiphons (`introitus`, `communio`); keys `commune/…` are the commons; `communia`: saint → commons named by the Missal; `pagesFr`: office key → page in the French Missal (AELF, 2021) |
| `rubrics.json` | `notes`: notes shown with the office; `patterns`: each kind of rubric and its status |
| `antiphons.vulgate.json` | address → antiphon found word for word in the Vulgate |

An address is `key|hour|index`. Psalms are numbered as in the Vulgate; `psalmHebrew` converts.
Keys: `adventus/1/feria-2`, `per-annum/19/feria-3`, `sancti/4/08-11`, `commune/4/virginum`, `psalterium/4/3/feria-3`.

`verified: false` marks a reading that could not be checked twice.
More detail, in French: [fr/DONNEES.md](fr/DONNEES.md).
