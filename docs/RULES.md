# Rules

Numbers such as GILH 236 refer to the *General Instruction of the Liturgy of the Hours*.

## 1. Where each element comes from

For each hour, the library stacks sources and takes the first one that has the element.

| Day | Order of sources |
|---|---|
| Weekday or Sunday | proper of the season → psalter → season |
| Solemnity, feast | proper of the day → common → Sunday or weekly psalter → season |
| Memorial | proper of the saint → common → weekday → psalter → season, with the limits below |

Every element has `from: { key, hour, index }`, so you can always see its source.

### Memorials (GILH 234–236)
- Psalms and their antiphons: from the weekday, unless the saint has proper ones.
- First reading of the Office of Readings: from the weekday.
- Second reading: the saint's; otherwise the common or the weekday.
- Daytime hours and Night Prayer: nothing of the saint. The prayer is the weekday's.
- Proper prayer of the saint: at Readings, Lauds and Vespers.

### Privileged days (17–24 December, Lent, Christmas octave)
A memorial becomes a commemoration: the office is the weekday's, and `office.commemoratio` names the saint.

## 2. Choosing the common

1. If the book names a common, it comes first.
2. Otherwise romcal's titles and commons are used (martyr, pastor, doctor, virgin…).
3. `office.commune` is the one used. **All the others are listed** in `office.options`, for example `commune:doctorum`.
4. `office.options` may also hold `feria` (use the weekday) and, on free Saturdays of Ordinary Time, `sancta-maria-in-sabbato`.

`officesOf(day)` builds every option for you.

## 3. Choices inside an element

When the book gives several texts, each has `choice`:
- `status: 'default'` — the best match for this day (a pope gets `pro-papa`);
- `status: 'option'` — also allowed;
- `tag` — what it is for;
- `group` — elements that replace one another.

Conditions that cannot be true that day (such as Easter antiphons in Advent) are removed.

## 4. Antiphons by season

The order is: proper of the day, season, psalter. At Easter, use "(T. P. allelúia)"; leave it out otherwise.
From 17 to 23 December, Vespers use the "O" antiphons, on Sundays too.

## 5. Doxologies

- Every psalm and canticle has `doxologia: 'gloria-patri'`, the Benedictus, Magnificat and Nunc dimittis included. They appear as `canticum-evangelicum`.
- **A psalm split into parts in the same hour**: `gloria-patri` after each part is the traditional way. GILH 124 also allows it only once, at the end. The parts where you may leave it out have `doxologiaAdLibitum: true`.
- The canticle of Daniel 3, 57-88 has `doxologia: 'propria'`: it ends with its own blessing.
- The `hymns` index says whether a hymn ends with a doxology, and lists `variableStanzas` (one stanza for a pope, another for a bishop…). The check is automatic: it looks for the names of God in the last stanza.

## 6. Who a prayer speaks to, and how it ends

The end printed in the Latin book gives the answer:

| Printed end | `ad` | `conclusio` | Prayers |
|---|---|---|---|
| *Per Dóminum*, *Per Christum* | `pater` | `per-filium` | 1649 |
| *Qui tecum vivit*, *Qui vivit* (the Son has just been named) | `pater` | `qui-tecum` | 75 |
| *Qui vivis* | `filius` | `qui-vivis` | 46 |

No prayer in these books speaks to the Holy Spirit. `conclusionOf(family, hour, lang)` gives:
- the **long** form at Readings, Lauds and Vespers;
- the **short** form at the daytime hours and Night Prayer.

### Which prayer, at which hour (GILH 198-200, 229-239)

| Day | Readings | Lauds, Vespers | Daytime hours |
|---|---|---|---|
| Sunday | day | day | day |
| Solemnity, feast | day | day | day |
| Memorial | saint | saint | weekday |
| Weekday, special seasons | day | day | day |
| Weekday, Ordinary Time | the week's Sunday | psalter | psalter |

Night Prayer always has its own prayer. "Saint" means the saint's own prayer; if there is none, one from the common.

## 7. First Vespers

Only for Sundays and solemnities. `vespersOf` compares today's and tomorrow's rank.
