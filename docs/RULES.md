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

## 8. The Easter Triduum and the Easter octave

romcal ranks the three holy days as plain weekdays in psalter week 1. The book says otherwise, so the library corrects it:

- **Psalter week**: the Triduum ends Holy Week, so it uses week 2 (Thursday evening Vespers: Ps 71 and Ap 11).
- **Daytime prayer** (Good Friday, Holy Saturday): one hour has its own psalms (None: Ps 39, 53, 87 on Friday; Ps 26, 29, 75 on Saturday). The other two take the complementary psalmody (Ps 119–124). One antiphon per hour, said before the psalms.
- **Night Prayer**: Sunday Night Prayer after Second Vespers (Ps 90), with the Lent antiphons. Instead of the short responsory: "Christus factus est" in the Triduum, "Hæc dies" in the Easter octave.
- **Lauds and Vespers**: the same antiphon replaces the short responsory. These elements carry `loco: true`.
- **Notes** (`office.notes`, per hour):
  - `cum-populo`: Office of Readings of Good Friday and Holy Saturday, to celebrate with the people before Lauds (GILH 210).
  - `tantum-qui-missae-vespertinae-non-intersunt`: Holy Thursday Vespers, only for those not at the evening Mass (GILH 209).
  - `tantum-qui-actioni-liturgicae-non-intersunt`: Good Friday Vespers, only for those not at the celebration of the Passion.
  - `tantum-qui-vigiliae-paschali-non-intersunt`: Holy Saturday Night Prayer, only for those not at the Easter Vigil.
- **Easter octave**: Lauds and Vespers take the psalms and antiphons of Easter Sunday. The dismissal "Deo grátias, allelúia, allelúia" is an element of type `dimissio`, at the end of the hour.

## 9. Before and after the Ascension

On Friday and Saturday of week 6 of Easter, the book gives two sets of intercessions and prayers. The "after the Ascension" set comes first (`default`), because the Ascension is usually kept on Thursday. The other set stays as an `option` for places that move the Ascension to Sunday.

## 10. Commemorations in Lent and Advent

A saint's day that falls in Lent may only have a Benedictus or Magnificat antiphon and a prayer, said after the prayer of the day. That antiphon is tagged `pro-commemoratione` and never replaces the day's own antiphon.

## 11. Prefaces

`prefacesOf(day)` gives the prefaces allowed at the Mass of the day. The first one is the default.

1. The prefaces printed in the Missal for that Mass (proper of seasons, proper of saints).
2. Otherwise, the prefaces of the saint's common (martyrs, pastors, virgins, saints, Blessed Virgin Mary…).
3. On weekdays, and as an option at memorials, the prefaces of the season: Advent I (until 16 December) or II; Christmas I–III (and Epiphany after 6 January); Lent I–IV, Passion I in week 5, Passion II in Holy Week; Easter I–V (and Ascension I–II after the Ascension); Sundays in Ordinary Time I–VIII; weekdays in Ordinary Time: common prefaces I–VI.

No preface on Good Friday and Holy Saturday: there is no Mass. The Easter Vigil belongs to Easter Sunday.
The Latin text of each preface is in the private package (`prefaceText(id)`).

## 12. Final antiphon to the Blessed Virgin Mary

Night Prayer ends with an antiphon to the Blessed Virgin Mary (`antiphona-finalis`). In Easter Time: *Regina cæli*. Otherwise, one of *Alma Redemptoris Mater*, *Ave, Regina cælorum*, *Salve, Regina*, *Sub tuum præsidium*, as options, in the order of the book. The book also allows other antiphons approved by the bishops' conference.

## 13. Notes from the book

`office.notes` gives, for an hour, a note from the book: `cum-populo`, `tantum-qui-…-non-intersunt`, `invitatorium-ante-laudes`, `dies-irae-ad-libitum`. The notes are listed in `data/rubrics.json`, with the day, the hour, the source and the Latin text. The code no longer writes them by hand.

## 14. Prayers of the Mass

`propersOf(day)` gives, for each Mass of the day, where each prayer is printed in the *Missale Romanum* (2008): entrance antiphon, collect, prayer over the offerings, communion antiphon, prayer after communion, prayer over the people (Lent).

1. Days with several Masses (Christmas, Easter, Pentecost, Holy Thursday) give each Mass: `in-vigilia`, `in-nocte`, `in-aurora`, `in-die`, `chrismatis`, `vespertinam`.
2. Weekdays in Ordinary Time: the collect of the Sunday before.
3. Christmas Time after 1 January: the weekday Masses, with a different collect before and after the Epiphany.
4. Saints: their own prayers; what is missing comes from the common named by the Missal ("De Communi martyrum… p. 915"). `communia` lists every common allowed; the first one fills `parts`.
5. Saints with no common named, and saints added after 2008 (not in the book): what is missing comes from the weekday (Advent, Christmas, Lent, Easter Time), or, in Ordinary Time, from the prayer over the offerings and the prayer after communion of the Sunday (GIRM 363).
6. Saturday of the Blessed Virgin Mary: the common of the Blessed Virgin Mary for the season.
7. A part may have several prayers, to choose from: `collecta-vel` ("Vel:" in the book), `collecta-pro-papa`, `collecta-pro-episcopo`. The first is the default.

The Latin text is in the private package (`properText(ref)`), and the French text of the French Missal (AELF, 2021) too (`properTextFr(ref)`, `prefaceTextFr(id)`). The French text was read from a scanned book: prayers whose first letters were repaired are listed in `propers.fr.relire.json`.
