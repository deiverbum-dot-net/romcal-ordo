import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createRequire } from 'node:module';
import * as O from '../dist/index.js';

const g = (n, s) => O.readings(n).filter((r) => r.slot === s).map((r) => r.ref);
test('lectionnaire : références sûres', () => {
  assert.deepEqual(g('62', 'evangelium'), ['Io 7, 37-39']);
  assert.ok(g('587', 'evangelium')[0].startsWith('Lc 1, 57'));
  assert.equal(O.readings('305', { weekday: 'I' }).find((r) => r.slot === 'lectio-1').ref.slice(0, 4), 'Hebr');
  assert.equal(O.readings('305', { weekday: 'II' }).find((r) => r.slot === 'lectio-1').ref.slice(0, 5), '1 Sam');
});
test('toutes les références se lisent', () => {
  for (const L of Object.values(O.lectionary)) for (const r of L) assert.ok(O.parseRef(r.ref), r.ref);
  for (const h of Object.values(O.hours)) for (const L of Object.values(h.hours)) for (const e of L)
    if (e.ref && e.type !== 'responsorium') assert.ok(O.parseRef(e.ref), e.ref);
});
test('conversions', () => {
  assert.deepEqual(O.toOsis('Is 2, 1-5'), ['isa.2.1-isa.2.5']);
  assert.deepEqual(O.toOsis('Act 7, 55–8, 1a'), ['acts.7.55-acts.8.1']);
  assert.equal(O.psalmHebrew(50), '51');
  assert.equal(O.psalmHebrew(113), '114-115');
});
test('la version libre ne contient aucun texte liturgique', () => {
  for (const [k, h] of Object.entries(O.hours)) for (const L of Object.values(h.hours)) for (const e of L)
    for (const f of ['text', 'title', 'announce']) assert.ok(!(f in e), `${k} ${f}`);
  for (const L of Object.values(O.lectionary)) for (const r of L) assert.ok(!('text' in r) && !('title' in r));
});
// Tests sur calendriers réels : définir ROMCAL_PATH (dossier rites/roman1969/dist) ou installer romcal.
let R, B;
try {
  const req = createRequire(import.meta.url), p = process.env.ROMCAL_PATH;
  R = req(p ? `${p}/cjs/romcal.js` : 'romcal').Romcal;
  B = req(p ? `${p}/bundles/general-roman/cjs` : '@romcal/calendar.general-roman').GeneralRoman_En;
} catch { /* romcal absent */ }
for (const opt of [{}, { epiphanyOnSunday: true, ascensionOnSunday: true, corpusChristiOnSunday: true }])
  test(`12 années complètes ${JSON.stringify(opt)}`, { skip: !R && 'romcal absent' }, async () => {
    for (let y = 2024; y < 2036; y++) {
      const cal = await new R({ localizedCalendar: B, scope: 'liturgical', ...opt }).generateCalendar(y);
      for (const [date, list] of Object.entries(cal)) for (const d of list) {
        const x = O.ordoOf(d), at = `${date} ${d.id}`, m = x.masses[0];
        if (d.id === 'holy_saturday') assert.equal(x.masses.length, 0); else assert.ok(m, at);
        if (m && ['dies', 'feria'].includes(m.kind) && !m.see)
          for (const s of ['lectio-1', 'psalmus', 'evangelium']) assert.ok(m.readings.some((r) => r.slot === s), `${at} ${s} ${m.olm}`);
        if (/^(holy_|thursday_of_the_lords|friday_of_the_pa|easter_sunday)/.test(d.id)) continue;
        for (const h of ['lectionis', 'laudes', 'tertia', 'sexta', 'nona', 'completorium']) {
          const t = (x.office.hours[h] ?? []).map((e) => e.type);
          assert.ok(t.includes('psalmus'), `${at} ${h} psaumes`);
          assert.ok(t.includes('oratio'), `${at} ${h} oraison`);
          assert.ok(t.includes(h === 'lectionis' ? 'lectio-prior' : 'lectio-brevis'), `${at} ${h} lecture`);
          if (h === 'lectionis') assert.ok(t.includes('lectio-altera'), `${at} patristique`);
          if (h === 'laudes') for (const q of ['antiphona-evangelica', 'preces', 'hymnus']) assert.ok(t.includes(q), `${at} ${q}`);
        }
      }
    }
  });
test('dates connues', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2026);
  const o = (k, i = 0) => O.ordoOf(cal[k][i]);
  assert.equal(o('2026-08-11').masses[0].olm, '414');                              // férie, 19e semaine, mardi
  assert.equal(o('2026-06-29').masses[0].olm, '591');                              // Pierre et Paul
  assert.equal(o('2026-06-11').masses[0].proper[0], 'lectio-1');                   // Barnabé : lecture propre
  assert.ok(o('2026-08-11').office.hours.lectionis.some((e) => e.from.key === 'sancti/4/08-11'));
  assert.equal(o('2026-11-28').office.psalterWeek, 2);
  const v = O.vespersOf(cal['2026-06-28'][0], cal['2026-06-29'][0]);
  assert.equal(v.hour, 'vesperae1'); assert.equal(v.of, 'peter_and_paul_apostles');
});
test('additions à l’OLM (après 1981)', () => {
  assert.deepEqual(O.lectionaryMeta['1003bis'].see, ['586', '587', '634']);
  assert.equal(O.lectionaryMeta['968bis'].section, 'de-misericordia-dei');
  assert.deepEqual(O.lectionaryMeta['529bis'].alleluiaFrom, { olm: '735', item: 2 });
  for (const e of Object.values(O.sanctoral)) if (/bis|ter/.test(e.mass ?? '') && e.mass[0] >= '0' && e.mass[0] <= '9') assert.ok(O.readings(e.mass).length >= 3, e.mass);
});

test('choix : le bon état de vie en premier, le reste étiqueté', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2026);
  const of = (k, opt) => O.officeOf(cal[k][0], opt);
  const hy = (k, h) => of(k).hours[h].filter((e) => e.type === 'hymnus').map((e) => e.choice && `${e.choice.status}:${e.choice.tag}`);
  assert.deepEqual(hy('2025-12-03', 'vesperae2'), [undefined]);   // un pasteur : un seul hymne, avec strophe de rechange
  const l = of('2025-12-03').hours.vesperae2, at = l.findIndex((e) => e.type === 'antiphona-evangelica');
  assert.equal(l.find((e) => e.name)?.name, 'Magnificat');
  assert.equal(l.find((e) => e.name)?.doxologia, 'gloria-patri');
  assert.equal(l.find((e) => e.type === 'oratio').conclusio, 'per-filium');
  const ors = of('2026-11-10').hours.laudes.filter((e) => e.type === 'oratio');
  assert.equal(ors[0].ad, 'pater');
  assert.equal(O.conclusionOf('per-filium', 'tertia'), 'Per Christum Dóminum nostrum.');
  assert.ok(of('2026-11-10').options.some((o) => o.tag === 'commune:doctorum'));
  assert.equal(of('2026-11-10', { commune: 'doctorum' }).commune, 'doctorum');
  // Une seule antienne par rang et par jour dans les psaumes, sauf choix étiqueté.
  for (const [k, list] of Object.entries(cal)) for (const d of list) for (const [h, l] of Object.entries(O.officeOf(d).hours)) {
    for (const g of Object.values(Object.groupBy(l.filter((e) => e.type === 'antiphona' && e.n), (e) => e.n)))
      assert.ok(g.length === 1 || g.filter((e) => e.choice?.status === 'default').length === 1, `${k} ${d.id} ${h} antienne ${g[0].n} x${g.length}`);
    const a = l.filter((e) => e.type === 'antiphona-evangelica');
    assert.ok(a.length < 2 || a.filter((e) => e.choice?.status === 'default').length === 1, `${k} ${d.id} ${h} ant. évangile x${a.length}`);
  }
});
test('mémoire : petites heures de la férie ; conclusions ; hymnes', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2026);
  const of = (k) => O.officeOf(cal[k][0]);
  const o = of('2025-12-03');
  assert.match(o.hours.sexta.find((e) => e.type === 'oratio').from.key, /^adventus\//);
  assert.equal(o.hours.laudes.find((e) => e.type === 'oratio').from.key, 'sancti/1/12-03');
  assert.match(O.conclusionOf('per-filium', 'laudes'), /^Per Dóminum nostrum/);
  assert.match(O.conclusionOf('qui-vivis', 'nona', 'fr'), /^Toi qui vis/);
  assert.ok(O.hymns['vir-celse-forma-fulgida'].variableStanzas.includes('pro-papa'));
  assert.ok(O.officesOf(cal['2026-07-18'][0]).some((x) => x.tag === 'sancta-maria-in-sabbato'));
});

test('oraisons du temps ordinaire et Gloria Patri entre les parties d’un psaume', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2026);
  const o = O.officeOf(cal['2026-07-14'][0]);
  const key = (h) => o.hours[h].find((e) => e.type === 'oratio').from.key;
  assert.match(key('lectionis'), /^per-annum/);
  for (const h of ['laudes', 'tertia', 'vesperae2']) assert.match(key(h), /^psalterium/);
  const ps = O.officeOf(cal['2025-12-03'][0]).hours.vesperae2.filter((e) => e.type === 'psalmus');
  assert.deepEqual(ps.map((e) => !!e.doxologiaAdLibitum), [true, false]);
});
