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

test('Triduum et octave de Pâques, comparés au livre', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2026);
  const off = (id) => O.officeOf(Object.values(cal).flat().find((d) => d.id === id));
  const refs = (o, h) => o.hours[h].filter((e) => e.type === 'psalmus' || e.type === 'canticum').map((e) => e.ref);
  const types = (o, h) => o.hours[h].map((e) => e.type);
  const thu = off('thursday_of_the_lords_supper'), fri = off('friday_of_the_passion_of_the_lord'), sat = off('holy_saturday');
  assert.deepEqual(refs(thu, 'vesperae2'), ['Ps 71, 1-11', 'Ps 71, 12-19', 'Ap 11, 17-18; 12, 10b-12a']);
  for (const o of [thu, fri, sat]) {
    assert.deepEqual(refs(o, 'completorium'), ['Ps 90']);
    const c = o.hours.completorium;
    assert.equal(c.filter((e) => e.type === 'responsorium-breve').length, 1);
    assert.match(c.find((e) => e.type === 'responsorium-breve').from.key, /^triduum/);
    assert.equal(c.filter((e) => e.type === 'oratio').length, 1);
    assert.equal(c[types(o, 'completorium').indexOf('psalmus') - 1].type, 'antiphona');
  }
  for (const o of [fri, sat]) {
    assert.deepEqual(refs(o, 'tertia'), ['Ps 119', 'Ps 120', 'Ps 121']);
    assert.deepEqual(refs(o, 'sexta'), ['Ps 122', 'Ps 123', 'Ps 124']);
    for (const h of ['tertia', 'sexta', 'nona']) { assert.equal(types(o, h).filter((x) => x === 'antiphona').length, 1); assert.equal(types(o, h)[0], 'hymnus'); assert.equal(types(o, h)[1], 'antiphona'); }
    for (const h of ['laudes', 'vesperae2']) { const t = types(o, h); assert.equal(t[t.indexOf('lectio-brevis') + 1], 'responsorium-breve'); assert.equal(t[0], 'hymnus'); }
  }
  assert.deepEqual(refs(fri, 'nona'), ['Ps 39, 2-14. 17-18', 'Ps 53, 3-6. 8-9', 'Ps 87']);
  assert.deepEqual(refs(sat, 'nona'), ['Ps 26', 'Ps 29', 'Ps 75']);
  assert.equal(sat.notes.completorium, 'tantum-qui-vigiliae-paschali-non-intersunt');
  for (const id of ['easter_monday', 'easter_friday']) {
    const o = off(id);
    for (const h of ['laudes', 'vesperae2']) assert.deepEqual(o.hours[h].filter((e) => e.type === 'antiphona').map((e) => e.n), [1, 2, 3], id + h);
    assert.equal(types(o, 'tertia').filter((x) => x === 'antiphona').length, 1);
    assert.ok(types(o, 'tertia').indexOf('antiphona') < types(o, 'tertia').indexOf('psalmus'));
    assert.equal(o.hours.completorium.filter((e) => e.type === 'oratio').length, 1);
  }
});
/** Contrôle d'ordre sur une année : chaque heure suit le plan du livre. */
test('ordre des éléments, chaque jour de l’année', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2027);
  for (const [k, l] of Object.entries(cal)) {
    const o = O.officeOf(l[0]);
    for (const [h, es] of Object.entries(o.hours)) {
      if (['invitatorium', 'lectionis'].includes(h) || !es.length) continue;
      const t = es.map((e) => e.type), p = t.findIndex((x) => x === 'psalmus' || x === 'canticum'), b = t.indexOf('lectio-brevis');
      const lastPs = Math.max(t.lastIndexOf('psalmus'), t.lastIndexOf('canticum'));
      assert.ok(p >= 0 && b > lastPs, `${k} ${h} lecture brève après les psaumes`);
      const def = es.filter((e) => e.choice?.status !== 'option');
      const texts = def.filter((e) => e.type === 'oratio').length; assert.equal(texts, 1, `${k} ${h} une oraison`);
    }
  }
});
test('préfaces, antienne à la Vierge et consignes', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2027);
  const day = (id) => Object.values(cal).flat().find((d) => d.id === id);
  assert.deepEqual(O.prefacesOf(day('advent_1_sunday')), ['adventus-1']);
  assert.deepEqual(O.prefacesOf(day('lent_1_sunday')), ['quadragesima-dominica-1']);
  assert.deepEqual(O.prefacesOf(day('most_holy_trinity')), ['trinitas']);
  assert.deepEqual(O.prefacesOf(day('friday_of_the_passion_of_the_lord')), []);
  assert.equal(O.prefacesOf(day('ordinary_time_2_sunday'))[0], 'dominicae-per-annum-1');
  for (const id of Object.keys(O.prefaceData.prefaces)) assert.ok(O.prefaceData.prefaces[id].page > 0, id);
  for (const [k, l] of Object.entries(cal)) for (const p of O.prefacesOf(l[0])) assert.ok(O.prefaceData.prefaces[p], `${k} ${p}`);
  const fin = (id) => O.officeOf(day(id)).hours.completorium.filter((e) => e.type === 'antiphona-finalis' && e.choice?.status !== 'option').map((e) => e.incipit);
  assert.deepEqual(fin('easter_time_4_tuesday'), ['Regína cæli, lætáre']);
  assert.deepEqual(fin('ordinary_time_2_tuesday'), ['Alma Redemptóris Mater']);
  assert.equal(O.officeOf(day('holy_saturday')).notes.completorium, 'tantum-qui-vigiliae-paschali-non-intersunt');
  assert.equal(O.officeOf(day('friday_of_the_passion_of_the_lord')).notes.lectionis, 'cum-populo');
});
test('prières propres de la messe', { skip: !R && 'romcal absent' }, async () => {
  const cal = await new R({ localizedCalendar: B, scope: 'liturgical' }).generateCalendar(2027);
  const day = (id) => Object.values(cal).flat().find((d) => d.id === id);
  const parts = (id, i = 0) => O.propersOf(day(id))[i].parts.map((p) => `${p.part}:${p.key}`);
  assert.deepEqual(parts('advent_1_sunday'), ['introitus', 'collecta', 'super-oblata', 'communio', 'post-communionem'].map((p) => `${p}:adventus/1/dominica`));
  assert.deepEqual(parts('ordinary_time_2_tuesday'), ['collecta:per-annum/2/dominica']);
  assert.deepEqual(O.propersOf(day('nativity_of_the_lord')).map((m) => m.mass), ['in-vigilia', 'in-nocte', 'in-aurora', 'in-die']);
  assert.deepEqual(O.propersOf(day('easter_sunday')).map((m) => m.mass), ['in-vigilia', 'in-die']);
  assert.deepEqual(O.propersOf(day('holy_saturday')), []);
  assert.equal(O.propersOf(day('easter_sunday'))[1].parts[0].refs[0], 'Cf. Ps 138, 18.5-6');
  // Mémoire : collecte propre, le reste du commun que le Missel indique.
  assert.deepEqual(parts('pius_francesco_forgione_priest'), ['introitus:commune/pastorum/3/b/1', 'collecta:sancti/09-23', 'super-oblata:commune/pastorum/3/b/1', 'communio:commune/pastorum/3/b/1', 'post-communionem:commune/pastorum/3/b/1']);
  assert.equal(O.propersOf(day('pius_francesco_forgione_priest'))[0].communia.length, 4);
  // Saint absent du Missel de 2008, au temps ordinaire : oraisons du dimanche.
  assert.deepEqual(parts('john_paul_ii_pope'), ['collecta:per-annum/29/dominica', 'super-oblata:per-annum/29/dominica', 'post-communionem:per-annum/29/dominica']);
  // Sainte Marie le samedi : commun de la Vierge Marie.
  const sm = Object.values(cal).flat().find((d) => d.id === 'saturday_memorial_of_the_blessed_virgin_mary');
  if (sm) assert.equal(O.propersOf(sm)[0].parts.find((p) => p.part === 'collecta').key, 'commune/beatae-mariae/1/1');
  for (const l of Object.values(cal)) for (const d of l) if (d.id !== 'holy_saturday') assert.ok(O.propersOf(d)[0]?.parts.some((p) => p.part === 'collecta'), d.id);
});
