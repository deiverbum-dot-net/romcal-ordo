# romcal-ordo

[romcal](https://github.com/romcal/romcal) tells you **which day** it is in the Catholic calendar.
This library tells you **what is read and prayed** on that day:

- **Mass**: reading references from the *Ordo Lectionum Missae* (1981), with later additions, the prefaces allowed each day and where each prayer of the Mass is printed (*Missale Romanum*, 2008);
- **Liturgy of the Hours**: psalms, canticles, readings, hymns, prayers and where each comes from (*Liturgia Horarum*).

It gives **references, not full texts**. It contains no Bible text, hymn text, patristic reading or prayer. The only texts are fixed formulas and antiphons that match the Vulgate word for word.

## Install

```sh
npm install romcal@dev @romcal/calendar.general-roman@dev
git clone https://github.com/deiverbum-dot-net/romcal-ordo.git && cd romcal-ordo && npm install && npm run build
```
Node 22 or later. Not on npm yet.

## Quick start

```js
import { Romcal } from 'romcal';
import { GeneralRoman_En } from '@romcal/calendar.general-roman';
import { ordoOf, officesOf, vespersOf, conclusionOf, toOsis } from '@deiverbum/ordo';

// 2027 = the liturgical year that starts in Advent 2026
const cal = await new Romcal({ localizedCalendar: GeneralRoman_En, scope: 'liturgical' }).generateCalendar(2027);
const day = cal['2026-12-03'][0];          // Saint Francis Xavier

const ordo = ordoOf(day);
ordo.masses;                               // possible Masses, with readings
ordo.prefaces;                             // ['pastores', 'sancti-1', 'sancti-2', 'adventus-1']
ordo.propers[0].parts;                     // collect, prayer over the offerings…: where each is printed
ordo.office.hours.laudes;                  // Morning Prayer, element by element
officesOf(day).map((x) => x.tag);          // ['default', 'feria']
vespersOf(day, cal['2026-12-04'][0]);      // this evening's Vespers

const prayer = ordo.office.hours.laudes.find((e) => e.type === 'oratio');
prayer.ad;                                 // 'pater' — the prayer speaks to the Father
conclusionOf(prayer.conclusio, 'laudes');  // 'Per Dóminum nostrum Iesum Christum…'
conclusionOf(prayer.conclusio, 'sexta');   // 'Per Christum Dóminum nostrum.'
```

## Main functions

| Function | What it gives |
|---|---|
| `ordoOf(day, options?)` | everything for one celebration |
| `ordoCalendar(calendar)` | everything for a whole year |
| `massesOf(day)` | Masses and readings |
| `prefacesOf(day)`, `prefaceData` | prefaces allowed at Mass, first one by default; title and page of each |
| `propersOf(day)`, `properData` | prayers of the Mass (entrance antiphon, collect, prayer over the offerings, communion antiphon, prayer after communion, prayer over the people): where each is printed |
| `rubrics` | notes from the book (`office.notes`) and what the library does with each kind of rubric |
| `officeOf(day, options?)` | all the hours |
| `officesOf(day)` | every permitted way to say the office, tagged |
| `vespersOf(today, tomorrow)` | this evening's Vespers (first Vespers if needed) |
| `communiaOf(day)` | the commons allowed, best first |
| `readings(number)` | one form of the lectionary, by its number |
| `hymns`, `patristic` | indexes of hymns and patristic readings |
| `publicTextOf(element)` | the antiphon, when it is word for word in the Vulgate |
| `conclusionOf`, `GLORIA_PATRI`, `GOSPEL_CANTICLE` | fixed formulas |
| `parseRef`, `toOsis`, `psalmHebrew` | convert references |

## Documentation

- [Rules](docs/RULES.md): how the office is put together
- [Using romcal](docs/ROMCAL.md): day, psalter week, season
- [Examples](docs/EXAMPLES.md)
- [Data format](docs/DATA.md)
- [Rubrics](docs/RUBRICS.md): every kind of rubric in the book, and whether it is handled
- [Working notes, in French](docs/fr/)

## Licence

Code: MIT. Data: CC0, for the rights the authors hold.
This is not an official publication of the Holy See.
