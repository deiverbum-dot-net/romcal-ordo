# Examples

`cal` is the calendar from the [quick start](../README.md#quick-start).

## Lauds on 3 December 2026

```js
for (const e of officeOf(cal['2026-12-03'][0]).hours.laudes) console.log(e.type, e.n ?? '', e.ref ?? e.incipit ?? '', e.from.key);
```
```
hymnus   Ínclitus rector pater atque prudens   commune/1/pastorum
antiphona 1                                    psalterium/1/1/feria-5
psalmus  Ps 56                                 psalterium/1/1/feria-5
canticum  Ier 31, 10-14                        psalterium/1/1/feria-5
psalmus  Ps 47                                 psalterium/1/1/feria-5
lectio-brevis  Hebr 13, 7-9a                   commune/1/pastorum
canticum-evangelicum  Lc 1, 68-79              ordinarium
oratio                                         sancti/1/12-03
```
(shortened) The psalms come from the weekday, the rest from the saint and the common.

## Let the user choose

```js
officesOf(cal['2026-12-07'][0]).map((x) => x.tag);   // Saint Ambrose: ['default', 'commune:doctorum', 'feria']
officeOf(cal['2026-12-07'][0], { commune: 'doctorum' });
officeOf(day, { memorialSource: 'feria' });
officeOf(day, { saturdayMary: true });
```

## Find the texts yourself

```js
toOsis('Hebr 13, 7-9a');                // look the passage up in your own Bible
const r = office.hours.lectionis.find((e) => e.type === 'lectio-altera');
r.author; r.source; r.incipit;          // e.g. 'Hom. 8, 6. 8. 9: PG 12, 206-209' (PG = Migne, Greek Fathers)
hymns['vir-celse-forma-fulgida'];       // uses, number of stanzas, doxology
```

## Add your own texts
Each element has a stable address: `${from.key}|${from.hour}|${from.index}`. Use it as the key of your own text file.
