import { GOSPEL_CANTICLE } from './fixed.js';
import { prefaceData, properData, rubrics, vulgateAntiphons, hours, lectionary, lectionaryMeta, sanctoral } from './data.js';
import { LDAY, OLM_COMMONS, ROMCAL_COMMONS, sundayLetter, temporalKeys, tempusKey, volume, weekdayNumber } from './keys.js';
import { profileOf, suits, type Profile } from './profile.js';
import type { Commune, DayOrdo, Hour, Mass, MassKind, MassPropers, Office, OfficeElement, OrdoOptions, ProperRef, Reading, ResolvedElement, RomcalCalendar, RomcalDay } from './types.js';

const FERIAL = new Set(['MEMORIAL', 'OPTIONAL_MEMORIAL']);
/** Du soir du Jeudi saint au Samedi saint. */
const isTriduum = (d: RomcalDay) => ['thursday_of_the_lords_supper', 'friday_of_the_passion_of_the_lord', 'holy_saturday'].includes(d.id);
const isMemorial = (d: RomcalDay) => FERIAL.has(d.rank);

/** Lectures d'un formulaire de l'OLM, filtrées selon les cycles du jour. */
const SLOTS = ['lectio-vt', 'lectio-1', 'psalmus', 'lectio-nt', 'lectio-2', 'alleluia', 'evangelium'];
export function readings(olm: string, cycle: { sunday?: 'A' | 'B' | 'C'; weekday?: 'I' | 'II' } = {}): Reading[] {
  const list = (lectionary[olm] ?? []).filter(
    (r) => (!r.year || (/^[ABC]$/.test(r.year) ? !cycle.sunday || r.year === cycle.sunday : !cycle.weekday || r.year === cycle.weekday)) && (!r.sundayYear || !cycle.sunday || r.sundayYear === cycle.sunday || r.alt),
  );
  return list.map((r, i) => ({ r, i })).sort((a, b) => (a.r.step ?? 0) - (b.r.step ?? 0) || SLOTS.indexOf(a.r.slot) - SLOTS.indexOf(b.r.slot) || a.i - b.i).map((x) => x.r);
}
function mass(kind: MassKind, olm: string, d: RomcalDay): Mass {
  const m: Mass = { kind, olm, readings: readings(olm, { sunday: sundayLetter(d), weekday: weekdayNumber(d) }) };
  const see = lectionaryMeta[olm]?.see;
  if (see) m.see = see;
  const al = lectionaryMeta[olm]?.alleluiaFrom;
  if (al) m.alleluiaFrom = al;
  return m;
}
/** Communs sous-entendus par les rubriques (« Psalmi de Communi… ») quand l'office propre n'en nomme pas en tête. */
const IMPLIED: Record<string, string> = {
  immaculate_conception_of_the_blessed_virgin_mary: 'beatae-mariae', mary_mother_of_god: 'beatae-mariae', assumption_of_the_blessed_virgin_mary: 'beatae-mariae', mary_mother_of_the_church: 'beatae-mariae',
  joseph_spouse_of_mary: 'sanctorum-virorum', nativity_of_john_the_baptist: 'sanctorum-virorum', peter_and_paul_apostles: 'apostolorum',
  stephen_the_first_martyr: 'unius-martyris', john_apostle: 'apostolorum', holy_innocents_martyrs: 'martyrum',
  commemoration_of_all_the_faithful_departed: 'defunctorum',
};
/** Communs d'un saint : ceux de la Liturgia Horarum, sinon ceux de romcal (saints inscrits après 1985). */
export function communiaOf(d: RomcalDay): Commune[] {
  const key = sanctiKey(d);
  const own = key ? hours[key]?.commune : undefined;
  if (d.id === SATURDAY_MARY) return [{ commune: 'beatae-mariae' }];
  if (own?.length) {
    // « Pro religiosis » est imprimé dans un seul titre : on le rattache au commun des saintes quand il s'agit d'une femme.
    const f = own.some((c) => c.commune === 'sanctarum-mulierum');
    return f ? own.map((c) => (c.commune === 'sanctorum-virorum' ? { ...c, commune: 'sanctarum-mulierum' } : c)) : own;
  }
  const implied = IMPLIED[d.id];
  if (implied) return [{ commune: implied }];
  return (d.commonsDef ?? []).flatMap((c) => (ROMCAL_COMMONS[c] ? [ROMCAL_COMMONS[c]] : []));
}
/** Clé du propre des saints : d'abord dans le volume du jour, sinon dans un autre. */
export function sanctiKey(d: RomcalDay): string | undefined {
  const day = sanctoral[d.id]?.hours;
  if (!day) return undefined;
  const v = volume(d);
  for (const q of [v, 1, 2, 3, 4]) {
    const k = `sancti/${q}/${day}`;
    if (hours[k]) return k;
  }
  return undefined;
}
/** Messes possibles ce jour-là, la première étant celle du jour. */
export function massesOf(d: RomcalDay): Mass[] {
  const t = temporalKeys(d);
  if (t) {
    const main: Mass[] = t.mass ? [mass(d.rank === 'WEEKDAY' && d.calendar.dayOfWeek !== 0 ? 'feria' : 'dies', t.mass, d)] : [];
    return [...main, ...(t.more ?? []).map((x) => mass(x.kind, x.olm, d))];
  }
  const s = sanctoral[d.id];
  const out: Mass[] = [];
  if (isMemorial(d) && d.weekday) {
    const w = temporalKeys(d.weekday);
    if (w?.mass) out.push(mass('feria', w.mass, d.weekday));
  }
  if (s?.mass) {
    const m = mass('sanctus', s.mass, d);
    if (!isMemorial(d)) m.kind = 'dies';
    if (s.proper) m.proper = s.proper;
    if (s.massSee) m.see = s.massSee;
    if (s.proper) out.unshift(m); else out.push(m);
  }
  if (s?.vigil) out.push(mass('vigilia', s.vigil, d));
  if (isMemorial(d) || !s?.mass)
    for (const c of communiaOf(d)) {
      const r = OLM_COMMONS[c.commune];
      if (r && !out.some((m) => m.kind === 'commune' && m.olm === `${r[0]}-${r[1]}`))
        out.push({ kind: 'commune', olm: `${r[0]}-${r[1]}`, readings: [], see: Array.from({ length: r[1] - r[0] + 1 }, (_, i) => `${r[0] + i}`) });
    }
  return out;
}

// ---- Préfaces ----------------------------------------------------------------
/** Préfaces des communs des saints, quand la messe n'en a pas de propre. */
const COMMON_PREFACES: Record<string, string[]> = {
  martyrum: ['martyres-1', 'martyres-2'], 'unius-martyris': ['martyres-1', 'martyres-2'], pastorum: ['pastores', 'sancti-1', 'sancti-2'],
  doctorum: ['pastores', 'sancti-1', 'sancti-2'], virginum: ['virgines', 'sancti-1', 'sancti-2'], religiosorum: ['virgines', 'sancti-1', 'sancti-2'],
  'sanctorum-virorum': ['sancti-1', 'sancti-2'], 'sanctarum-mulierum': ['sancti-1', 'sancti-2'], educatorum: ['sancti-1', 'sancti-2'],
  'operum-misericordiae': ['sancti-1', 'sancti-2'], apostolorum: ['apostoli-1', 'apostoli-2'], 'beatae-mariae': ['maria-1', 'maria-2'],
  dedicationis: ['dedicatio-1', 'dedicatio-2'], defunctorum: ['defuncti-1', 'defuncti-2', 'defuncti-3', 'defuncti-4', 'defuncti-5'],
};
const nums = (base: string, n: number) => Array.from({ length: n }, (_, i) => `${base}-${i + 1}`);
/** Préfaces du temps, pour les jours sans préface propre (rubriques du Missel en tête de chaque préface). */
function seasonPrefaces(d: RomcalDay): string[] {
  const md = d.date.slice(5), w = d.calendar.weekOfSeason, dow = d.calendar.dayOfWeek;
  switch (d.seasons[0]) {
    case 'ADVENT': return [md >= '12-17' ? 'adventus-2' : 'adventus-1'];
    case 'CHRISTMAS_TIME': return /_after_epiphany$/.test(d.id) ? ['epiphania', ...nums('nativitas', 3)] : nums('nativitas', 3);
    case 'LENT': return d.id.startsWith('holy_') || d.id.startsWith('palm_') ? ['passio-2'] : w === 5 && dow > 0 ? ['passio-1'] : nums('quadragesima', 4);
    case 'EASTER_TIME': return [...nums('paschalis', 5), ...(w === 7 || (w === 6 && dow >= 4) ? nums('ascensio', 2) : [])];
    case 'ORDINARY_TIME': return dow === 0 ? nums('dominicae-per-annum', 8) : nums('communis', 6);
  }
  return [];
}
/** Préfaces possibles à la messe du jour, la première par défaut : celle du propre, puis du commun, puis du temps. */
export function prefacesOf(d: RomcalDay): string[] {
  if (d.id === 'friday_of_the_passion_of_the_lord' || d.id === 'holy_saturday') return [];   // pas de messe (la Vigile pascale appartient au dimanche)
  const P = prefaceData.masses, out: string[] = [];
  const add = (l?: string[]) => { for (const x of l ?? []) if (!out.includes(x)) out.push(x); };
  const t = temporalKeys(d);
  if (t) { add(P[t.office]); for (const a of t.also ?? []) add(P[a]); }
  else {
    add(P[`sancti/${d.date.slice(5)}`]);
    for (const c of communiaOf(d)) add(COMMON_PREFACES[c.commune]);
    if (d.id === SATURDAY_MARY) add(COMMON_PREFACES['beatae-mariae']);
  }
  // Fériés et mémoires : la préface du temps (aux mémoires, au choix après celle du saint).
  if (!out.length || isMemorial(d)) add(seasonPrefaces(d.weekday ?? d));
  return out;
}

// ---- Prières propres de la messe ---------------------------------------------
const PARTS = ['introitus', 'collecta', 'super-oblata', 'communio', 'post-communionem', 'super-populum'];
/** Partie liturgique d'un nom de données : « collecta-vel », « collecta-pro-papa », « collecta-post-epiphaniam » → collecta. */
const slotOf = (name: string) => [...PARTS].sort((a, b) => b.length - a.length).find((p) => name.startsWith(p)) ?? name;
/** Les prières d'une messe du Missel (`key`, `mass`), dans l'ordre de la messe ; plusieurs pour une partie : au choix, la première par défaut. */
export function missalParts(key: string, mass = '', keep: (name: string) => boolean = () => true): ProperRef[] {
  const m = properData.masses[key]?.[mass];
  if (!m) return [];
  const names = ['introitus', ...(m.parts ?? []), 'communio'].filter(keep);
  names.sort((a, b) => PARTS.indexOf(slotOf(a)) - PARTS.indexOf(slotOf(b)));
  const out: ProperRef[] = [];
  for (const name of names) {
    const refs = name === 'introitus' || name === 'communio' ? m[name] : undefined;
    if ((name === 'introitus' || name === 'communio') && !refs) continue;
    const r: ProperRef = { part: slotOf(name), key, mass };
    if (r.part !== name) r.name = name;
    if (refs) r.refs = refs;
    out.push(r);
  }
  return out;
}
/** Communs de la Vierge Marie selon le temps (sainte Marie le samedi). */
function maryCommons(d: RomcalDay): string[] {
  const sec = ({ ADVENT: '2', CHRISTMAS_TIME: '3', EASTER_TIME: '4' } as Record<string, string>)[d.seasons[0]] ?? '1';
  return Object.keys(properData.masses).filter((k) => k.startsWith(`commune/beatae-mariae/${sec}/`));
}
/**
 * Prières de la messe du jour, d'après le Missel romain (2008) : pour chacune, où elle est imprimée.
 * Fériés du temps ordinaire : la collecte du dimanche. Temps de Noël après le 1er janvier : messes de férie (collecte
 * différente avant et après l'Épiphanie). Saints : leurs prières propres ; ce qui manque vient du commun que le Missel
 * indique (le premier ; les autres sont dans `communia`), sinon de la férie, ou au temps ordinaire des oraisons
 * d'un dimanche (PGMR 363).
 */
export function propersOf(d: RomcalDay): MassPropers[] {
  if (d.id === 'holy_saturday') return [];
  const t = temporalKeys(d), dow = d.calendar.dayOfWeek;
  let key: string, keep: ((n: string) => boolean) | undefined;
  let m: RegExpExecArray | null;
  if (t && (m = /^per-annum\/(\d+)\/(feria-\d|sabbatum)$/.exec(t.office))) { key = `per-annum/${m[1]}/dominica`; keep = (n) => slotOf(n) === 'collecta'; }
  else if (t && /^nativitas\/01-\d\d$/.test(t.office)) { key = `nativitas/${LDAY[dow]}`; keep = (n) => n !== 'collecta-post-epiphaniam'; }
  else if (t && /^epiphania\/(feria-\d|sabbatum)$/.test(t.office)) { key = `nativitas/${LDAY[dow]}`; keep = (n) => slotOf(n) !== 'collecta' || n === 'collecta-post-epiphaniam'; }
  else if (t) key = [t.office, ...(t.also ?? [])].map((k) => k.replace(/^sancti\/\d\//, 'sancti/')).find((k) => properData.masses[k]) ?? t.office;
  else key = d.id === SATURDAY_MARY ? '' : `sancti/${d.date.slice(5)}`;
  const out: MassPropers[] = Object.keys(properData.masses[key] ?? {}).map((mass) => ({ mass, parts: missalParts(key, mass, keep) }));
  if (t || !d.weekday) return out;
  // Saint : ce qui manque vient du commun indiqué, sinon de la férie (au temps ordinaire, des oraisons d'un dimanche).
  const communia = d.id === SATURDAY_MARY ? maryCommons(d) : properData.communia[key] ?? [];
  const w = temporalKeys(d.weekday), ot = w && /^per-annum\/(\d+)\//.exec(w.office);
  const fill = communia.length ? missalParts(communia[0]) :
    ot ? missalParts(`per-annum/${ot[1]}/dominica`, '', (n) => !['introitus', 'communio'].includes(n)) : propersOf(d.weekday)[0]?.parts ?? [];
  if (!out.length) out.push({ mass: '', parts: [] });
  for (const p of out) {
    if (communia.length) p.communia = communia;
    const has = new Set(p.parts.map((x) => x.part));
    p.parts.push(...fill.filter((x) => !has.has(x.part)));
    p.parts.sort((a, b) => PARTS.indexOf(a.part) - PARTS.indexOf(b.part));
  }
  return out;
}

// ---- Office ----------------------------------------------------------------
/** Catégories d'éléments : chacune est prise en bloc dans la première couche qui la contient. */
const CAT: Record<string, string> = {
  psalmus: 'psalmi', canticum: 'psalmi', antiphona: 'psalmi', hymnus: 'hymnus', versus: 'versus', 'lectio-prior': 'prior', 'lectio-altera': 'altera',
  'lectio-brevis': 'brevis', 'responsorium-breve': 'resp-breve', 'antiphona-evangelica': 'ant-ev', preces: 'preces', oratio: 'oratio', evangelium: 'evangelium', 'antiphona-finalis': 'finalis',
};
const ORDER = ['hymnus', 'psalmi', 'versus', 'prior', 'resp-prior', 'altera', 'resp-altera', 'evangelium', 'te-deum', 'brevis', 'resp-breve', 'ant-ev', 'preces', 'oratio', 'dimissio', 'finalis'];
const ROMAN: Record<string, number> = { i: 1, ii: 2, iii: 3, iv: 4, v: 5, vi: 6, vii: 7 };
/** La condition imprimée (« Tempore paschali », « Dom. II Adventus ») vaut-elle ce jour ? `undefined` : on ne sait pas. */
function applies(when: string, d: RomcalDay): boolean | undefined {
  const season = d.seasons[0], w = d.calendar.weekOfSeason, dow = d.calendar.dayOfWeek, md = d.date.slice(5);
  const holy = season === 'PASCHAL_TRIDUUM' || d.id.startsWith('holy_') || d.id.startsWith('palm_');
  const lastPart = /(tempore-(?:quadragesimae|paschali))$/.exec(when)?.[1];
  if (lastPart && lastPart !== when) return applies(lastPart, d);
  // Complies : ces trois titres se partagent les jours.
  const octave = /^easter_(sunday|monday|tuesday|wednesday|thursday|friday|saturday)$/.test(d.id) || d.id === 'divine_mercy_sunday' || d.id === 'easter_time_2_sunday';
  if (when === 'per-octavam-paschae') return octave;
  if (when === 'dominicis-et-per-octavam-paschae') return octave || dow === 0 || (dow === 6 && !isTriduum(d) && d.rank !== 'SOLEMNITY');
  if (when === 'triduo-paschali-et-in-sollemnitatibus') return isTriduum(d) || (d.rank === 'SOLEMNITY' && dow !== 0 && !octave);
  if (when === 'in-sollemnitatibus') return d.rank === 'SOLEMNITY' && dow !== 0 && !octave;
  if (when === 'pro-commemoratione') return false;
  if (when === 'extra-tempus-paschale') return season !== 'EASTER_TIME';
  // Fixée au jeudi, l'Ascension est passée ; là où elle est remise au dimanche, l'autre texte reste proposé.
  if (when === 'post-ascensionem') return true;
  if (when === 'in-nativitate-domini') return md === '12-25';
  if (when === 'in-sollemnitate-sanctae-dei-genetricis-mariae') return md === '01-01';
  if (when === 'tempore-quadragesimae') return season === 'LENT' && !(holy && dow > 0);
  if (when === 'tempore-paschali') return season === 'EASTER_TIME';
  if (when.startsWith('tempore-adventus')) return season === 'ADVENT';
  if (when.startsWith('tempore-nativitatis')) return season === 'CHRISTMAS_TIME';
  if (/ante-diem-24-decembris$/.test(when)) return season === 'ADVENT' && md >= '12-17' && md <= '12-23';
  if (when === 'die-24-decembris') return md === '12-24';
  if (/hebdomadae-sanctae$|in-cena-domini$/.test(when)) return holy && dow > 0;
  const m = /^dom-(.*)$/.exec(when);
  if (m && /adventus|quadragesimae|paschae|palmis|nativitatem/.test(m[1])) {
    if (dow !== 0) return false;
    if (/nativitatem/.test(m[1])) return d.id === 'second_sunday_after_christmas';
    if (/palmis/.test(m[1]) && d.id.startsWith('palm_')) return true;
    const s = /adventus/.test(m[1]) ? 'ADVENT' : /paschae/.test(m[1]) ? 'EASTER_TIME' : 'LENT';
    return season === s && !d.id.startsWith('palm_') && m[1].split('-').some((x) => ROMAN[x] === w);
  }
  return undefined;
}
/** Garde, parmi des variantes selon le temps, celles du jour ; les variantes au choix restent. */
function seasonal(list: Cell[], d: RomcalDay): Cell[] {
  // Complies n'ont pas de propre en Semaine sainte : ce qui est « du Carême » y sert encore.
  const lent = (c: Cell) => c.e.from.key.startsWith('completorium') && c.when === 'tempore-quadragesimae' && (d.seasons[0] === 'LENT' || isTriduum(d) || d.id === 'holy_thursday');
  const ok = list.filter((c) => !c.when || lent(c) || applies(c.when, d) !== false);
  const special = new Set(ok.filter((c) => c.e.type === 'antiphona' && c.e.when && c.e.n !== undefined && applies(c.e.when, d)).map((c) => c.e.n));
  return ok.filter((c) => {
    if (c.e.type === 'antiphona' && !c.e.when && special.has(c.e.n)) return false;
    // Vêpres du dimanche (vol. II) : 1 P 2 en Carême, Ap 19 au temps pascal.
    if (c.e.from.hour === 'vesperae2' && c.e.from.key.startsWith('psalterium/2/')) {
      if (c.e.ref?.startsWith('1 Petr 2')) return d.seasons[0] === 'LENT';
      if (c.e.type === 'canticum' && c.e.ref?.startsWith('cf. Ap 19')) return d.seasons[0] !== 'LENT';
    }
    return true;
  });
}
interface Layer { key: string; hour?: string; only?: ReadonlySet<string>; not?: ReadonlySet<string> }
interface Cell { cat: string; e: ResolvedElement; unit: number; when?: string }

function cells(key: string, hour: string): Cell[] {
  const entry = hours[key];
  if (!entry) return [];
  const names = hour === 'vesperae2' ? ['vesperae2', 'vesperae'] : hour === 'vesperae1' ? (key.startsWith('tempus') ? ['vesperae1', 'vesperae'] : ['vesperae1']) : [hour];
  for (const h of names) {
    const list = entry.hours[h];
    if (!list) continue;
    let last = 'prior', unit = 0, when: string | undefined;
    return list.map((e, index) => {
      if (e.type === 'lectio-prior') last = 'prior';
      if (e.type === 'lectio-altera') last = 'altera';
      const cat = e.type === 'responsorium' ? `resp-${last}` : e.incipit === 'Te Deum' ? 'te-deum' : CAT[e.type] ?? e.type;
      // Un répons appartient à la lecture qui le précède, avec sa condition.
      if (e.type !== 'responsorium') { unit = index; when = e.when; }
      return { cat, unit, when, e: { ...e, from: { key, hour: h, index } } };
    });
  }
  return [];
}
function minor(key: string, hour: string): Cell[] {
  // Psalmodie de l'heure médiane, commune à tierce, sexte et none, puis ce qui est propre à l'heure.
  // Les antiennes d'abord : elles se disent autour des psaumes.
  const raw = cells(key, hour), own = [...raw.filter((c) => c.e.type === 'antiphona'), ...raw.filter((c) => c.e.type !== 'antiphona')], printed = cells(key, 'media').filter((c) => c.cat === 'psalmi'), all = key.endsWith('complementaria') || own.some((c) => c.e.type === 'antiphona') ? printed.filter((c) => c.e.type !== 'antiphona') : printed;
  const i = ['tertia', 'sexta', 'nona'].indexOf(hour);
  const media = key.endsWith('/complementaria') ? all.slice(3 * i, 3 * i + 3) : all;
  const isAnt = own.some((c) => c.e.type === 'psalmus' || c.e.type === 'canticum');
  const ants = own.filter((c) => c.e.type === 'antiphona');
  return isAnt ? own : [...ants, ...media, ...own.filter((c) => c.e.type !== 'antiphona')];
}
/** Parmi les variantes d'un même élément : écarte celles d'un autre état de vie, met en tête celle qui convient le mieux, étiquette les autres. */
function choose(cat: string, list: Cell[], p: Profile, d: RomcalDay): Cell[] {
  const groups = new Map<string, Cell[]>();
  for (const c of list) {
    const g = cat === 'psalmi' ? (c.e.type === 'antiphona' && c.e.n !== undefined ? `${cat}-${c.e.n}` : '') : cat.replace('resp-prior', 'prior').replace('resp-altera', 'altera');
    const fixed = g === '' || cat === 'versus' || (cat === 'preces' && !c.when?.endsWith('-ascensionem')) || cat === 'te-deum';
    const key = fixed ? `#${c.e.from.key}${c.e.from.index}` : g;
    (groups.get(key) ?? groups.set(key, []).get(key)!).push(c);
  }
  const out: Cell[] = [];
  for (const [g, cs] of groups) {
    const units = [...new Set(cs.map((c) => c.unit))];
    // Une veillée ou une lecture en plusieurs parties n'est pas un choix : il faut une condition ou un « alt ».
    if (units.length < 2 || !cs.some((c) => c.when || c.e.alt)) { out.push(...cs); continue; }
    const scored = units.map((u) => {
      const own = cs.filter((c) => c.unit === u), when = own[0].when;
      const season = when ? applies(when, d) : undefined;
      const s = !when ? 1 : season ? 3 : suits(when, p);
      return { own, when, s };
    });
    let keep = scored.filter((x) => x.s !== false);
    if (!keep.length) keep = scored;
    const best = keep.reduce((a, b) => ((b.s || 0) > (a.s || 0) ? b : a));
    const sorted = [best, ...keep.filter((x) => x !== best)];
    for (const x of sorted) for (const c of x.own)
      out.push(sorted.length < 2 ? c : { ...c, e: { ...c.e, choice: { status: x === best ? 'default' : 'option', tag: x.when ?? 'communis', group: g } } });
  }
  return out;
}
function assemble(hour: Hour, layers: Layer[], d: RomcalDay, p: Profile): ResolvedElement[] {
  const got = new Map<string, Cell[]>();
  let antiphons: Cell[] | undefined;
  for (const l of layers) {
    const raw = hour === 'tertia' || hour === 'sexta' || hour === 'nona' ? minor(l.key, hour) : cells(l.key, l.hour ?? hour);
    const usable = seasonal(raw, d).filter((c) => !(c.e.fromSeason && !c.e.incipit));
    const by = new Map<string, Cell[]>();
    const at = usable.find((c) => c.cat === 'psalmi')?.e;
    for (const c of usable) {
      // « Deus, in adiutorium » : verset d'ouverture, avant les psaumes.
      if (c.cat === 'versus' && l.key.startsWith('psalterium') && c.e.from.hour === at?.from.hour && c.e.from.index < at.from.index) continue;
      // Le verset d'ouverture imprimé au psautier ne concerne pas laudes et vêpres.
      if (c.cat === 'versus' && l.key.startsWith('psalterium') && (hour === 'laudes' || hour.startsWith('vesperae'))) continue;
      if (l.only && !l.only.has(c.cat)) continue;
      if (l.not?.has(c.cat)) continue;
      (by.get(c.cat) ?? by.set(c.cat, []).get(c.cat)!).push(c);
    }
    for (const [cat, list] of by) {
      if (cat === 'psalmi') {
        if (got.has(cat)) continue;
        if (list.some((c) => c.e.type !== 'antiphona')) {
          const keep = antiphons ? list.filter((c) => c.e.type !== 'antiphona') : list;
          got.set(cat, weave(antiphons, keep));
        } else antiphons ??= list;
      } else if (!got.has(cat)) got.set(cat, list);
    }
    // Le répons suit la lecture dont il dépend : pas de répons d'une autre couche.
    for (const k of ['prior', 'altera']) if (by.has(k) && got.get(k) === by.get(k) && !by.has(`resp-${k}`) && !got.has(`resp-${k}`)) got.set(`resp-${k}`, []);
  }
  if (!got.has('psalmi') && antiphons) got.set('psalmi', antiphons);
  // Lecture et répons restent groupés : chaque variante est suivie du sien.
  for (const k of ['prior', 'altera']) {
    const a = got.get(k), r = got.get(`resp-${k}`) ?? [];
    if (!a) continue;
    const same = r.length > 0 && r[0].e.from.key === a[0].e.from.key;
    const all = choose(k, same ? [...a, ...r] : a, p, d);
    const merged = [...new Set(all.map((c) => c.unit))].flatMap((u) => all.filter((c) => c.unit === u));
    got.set(k, merged);
    if (same) got.set(`resp-${k}`, []);
  }
  for (const [k, l] of got) if (!['prior', 'altera', 'resp-prior', 'resp-altera'].includes(k)) got.set(k, choose(k, l, p, d));
  const cats = [...ORDER, ...[...got.keys()].filter((c) => !ORDER.includes(c))];
  return cats.flatMap((c) => got.get(c) ?? []).map((c) => c.e);
}
/** Place des antiennes propres devant les psaumes d'une autre couche. */
function weave(ants: Cell[] | undefined, ps: Cell[]): Cell[] {
  if (!ants) return ps;
  const ns = [...new Set(ants.map((a) => a.e.n ?? 0))];
  if (ns.length === 1 || ps.length < ns.length) return [...ants, ...ps];
  return ps.flatMap((p, i) => [...ants.filter((a) => (a.e.n ?? 0) === ns[i]), p]);
}
const HOURS: Hour[] = ['invitatorium', 'lectionis', 'laudes', 'tertia', 'sexta', 'nona', 'vesperae1', 'vesperae2', 'completorium'];
const PSALMI = new Set(['psalmi']);
const MINOR = new Set<Hour>(['tertia', 'sexta', 'nona']);

const SATURDAY_MARY = 'saturday_memorial_of_the_blessed_virgin_mary';
/** Samedi férié du temps ordinaire : la mémoire de sainte Marie est permise. */
export function canHaveSaturdayMary(d: RomcalDay): boolean {
  return d.calendar.dayOfWeek === 6 && d.seasons[0] === 'ORDINARY_TIME' && (d.rank === 'WEEKDAY' || d.rank === 'OPTIONAL_MEMORIAL');
}
/** Toutes les façons permises de dire l'office ce jour-là, la première étant celle par défaut. */
export function officesOf(d: RomcalDay): { tag: string; office: Office }[] {
  const first = officeOf(d);
  return [{ tag: 'default', office: first }, ...first.options.map((o) => ({ tag: o.tag, office: officeOf(d, o.options) }))];
}
/** Office complet d'une célébration : chaque élément est une référence, avec sa provenance. */
export function officeOf(day0: RomcalDay, opt: OrdoOptions = {}): Office {
  const saturday = canHaveSaturdayMary(day0);
  const d = opt.saturdayMary && saturday ? { ...day0, id: SATURDAY_MARY, rank: 'OPTIONAL_MEMORIAL', weekday: day0.weekday ?? day0 } : day0;
  // Le Triduum achève la Semaine sainte (semaine II du psautier) ; romcal y annonce déjà la semaine I.
  const triduum = isTriduum(d);
  const v = volume(d), w = (triduum ? 2 : +(d.cycles.psalterWeek ?? 'WEEK_1').slice(-1)) as 1 | 2 | 3 | 4;
  const dow = d.calendar.dayOfWeek, day = LDAY[dow];
  const t = temporalKeys(d), ferial = isMemorial(d) ? d.weekday ?? undefined : undefined;
  const ft = ferial ? temporalKeys(ferial) : undefined;
  const proper = t ? t.office : d.id === SATURDAY_MARY ? `commune/${v}/sanctae-mariae-in-sabbato` : sanctiKey(d);
  const communia = t && !IMPLIED[d.id] ? [] : communiaOf(d);
  const chosen = communia.find((c) => c.commune === opt.commune && (!opt.pro || c.pro === opt.pro)) ?? communia.find((c) => c.commune === opt.commune) ?? communia[0];
  const common = chosen ? `commune/${v}/${chosen.commune}` : undefined;
  const profile = profileOf(d, communia);
  const solemn = d.rank === 'SOLEMNITY' , feast = d.rank === 'FEAST', sunday = dow === 0;
  const reduced = !!ferial && (/^advent_december|^christmas_octave/.test(ferial.id) || ['LENT'].includes(ferial.seasons[0] ?? ''));
  const psalter = `psalterium/${v}/${w}/${day}`, sunday1 = `psalterium/${v}/1/dominica`, tempus = tempusKey(d) ?? (ferial ? tempusKey(ferial) : undefined);
  const office: Office = { keys: [], volume: v, psalterWeek: w, communia, options: [], paschal: d.seasons[0] === 'EASTER_TIME', hours: {} };
  if (chosen) {
    if (opt.memorialSource !== 'feria') office.commune = chosen.commune;
    for (const c of communia)
      if (c !== chosen || opt.memorialSource === 'feria') office.options.push({ tag: `commune:${c.commune}${c.pro ? `/${c.pro}` : ''}`, options: { commune: c.commune, ...(c.pro && { pro: c.pro }) } });
    if (ferial && !reduced && opt.memorialSource !== 'feria') office.options.push({ tag: 'feria', options: { memorialSource: 'feria' } });
  }
  if (saturday && !opt.saturdayMary) office.options.push({ tag: 'sancta-maria-in-sabbato', options: { saturdayMary: true } });
  const main: string[] = [];
  if (reduced) { main.push(ft!.office); if (proper) office.commemoratio = proper; }
  else { if (proper) main.push(proper); }
  for (const hour of HOURS) {
    const layers: Layer[] = main.map((key) => ({ key }));
    // Dimanche à partir du 17 décembre : lectures du jour du mois, antienne « O » du soir.
    if (t?.extra && hour === 'lectionis') layers.push({ key: t.extra, not: PSALMI });
    if (t?.extra && (hour === 'vesperae2' || hour === 'laudes')) layers.unshift({ key: t.extra, only: new Set(['ant-ev']) });
    if (d.id === 'christmas_time_january_6' && hour === 'lectionis') layers.push({ key: 'epiphania/baptisma-domini', only: new Set(['altera', 'resp-altera']) });
    for (const key of t?.also ?? []) if (key !== 'pascha/1/dominica' || MINOR.has(hour)) layers.push({ key });
    // Octave de Pâques : antiennes des psaumes du dimanche de la Résurrection.
    if (/^pascha\/(1\/(feria|sabbatum)|2\/dominica)/.test(t?.office ?? '') && (hour === 'laudes' || hour === 'vesperae2' || hour === 'vesperae1')) layers.push({ key: 'pascha/1/dominica', hour: hour === 'vesperae1' ? 'vesperae2' : hour, only: PSALMI });
    if (MINOR.has(hour) && tempus && !(ferial && !reduced)) layers.push({ key: tempus, only: PSALMI });
    const ferialLayer = (): void => {
      if (!ft) return;
      for (const key of [ft.office, ...(ft.also ?? [])]) layers.push({ key });
    };
    if (hour === 'completorium') {
      const key = solemn || sunday || triduum ? 'post-2-vesperas' : dow === 6 ? 'post-1-vesperas' : day;
      // Triduum et octave de Pâques : une antienne à la place du répons (« Christus factus est », « Hæc dies »).
      if (triduum) layers.push({ key: t!.office, hour: 'vesperae2', only: new Set(['resp-breve']) });
      else if (t?.office.startsWith('pascha/1/') || t?.office === 'pascha/2/dominica') layers.push({ key: 'pascha/1/dominica', hour: 'vesperae2', only: new Set(['resp-breve']) });
      layers.push({ key: `completorium/${v}/${key}` });
      // Puis une antienne à la Vierge : au choix, sauf au temps pascal (Regina cæli).
      layers.push({ key: 'antiphonae-finales' });
    } else if (ferial && !reduced) {
      // Mémoires : psalmodie de la férie sauf psaumes propres ; première lecture et petites heures de la férie.
      if (MINOR.has(hour)) { layers.length = 0; ferialLayer(); layers.push({ key: psalter }); }
      else if (hour === 'lectionis') {
        for (const key of [ft!.office, ...(ft!.also ?? [])]) layers.push({ key, only: new Set(['versus', 'prior', 'resp-prior']) });
        layers.push({ key: psalter, only: new Set(['psalmi', 'versus']) });
        if (common && opt.memorialSource !== 'feria') layers.push({ key: common, only: new Set(['altera', 'resp-altera', 'hymnus', 'oratio']) });
        ferialLayer();
        layers.push({ key: psalter });
      } else if (hour !== 'vesperae1') {
        layers.push({ key: ft!.office, only: PSALMI }, { key: psalter, only: PSALMI });
        if (common && opt.memorialSource !== 'feria') layers.push({ key: common, not: PSALMI });
        ferialLayer();
        layers.push({ key: psalter });
      }
    } else {
      if (common && !MINOR.has(hour)) layers.push({ key: common });
      if (hour === 'vesperae1') { if (sunday) layers.push({ key: psalter }); }
      else if (MINOR.has(hour)) {
        if (common) layers.push({ key: common });
        if (solemn || triduum) layers.push(sunday ? { key: psalter } : { key: `psalterium/${v}/complementaria` }, { key: triduum ? `psalterium/${v}/complementaria` : sunday1 });
        else layers.push({ key: psalter });
      } else if ((solemn || feast) && !sunday) layers.push({ key: sunday1, only: new Set(['psalmi', 'hymnus', 'versus']) }, { key: psalter });
      else layers.push({ key: psalter });
    }
    if (triduum) layers.push({ key: 'tempus/quadragesima-2', only: new Set(['hymnus']) });
    if (tempus && hour !== 'vesperae1') layers.push({ key: tempus, ...(d.rank !== 'SOLEMNITY' && { not: new Set(['dimissio']) }) });
    // Hymnes « de tous les jours » : petites heures et complies.
    if (MINOR.has(hour)) layers.push({ key: 'tempus/adventus-1', only: new Set(['hymnus']) });
    if (hour === 'completorium') layers.push({ key: `ordinarium/${v}/preces-seu-intercessiones`, only: new Set(['hymnus']) });
    if (tempus && hour === 'vesperae1') layers.push({ key: tempus, only: new Set(['hymnus']) });
    // « vesperae1 » n'existe que pour les dimanches, les solennités et les fêtes du Seigneur tombant un dimanche.
    if (hour === 'vesperae1' && !(sunday || solemn)) continue;
    if (hour === 'vesperae1') for (const l of tempus ? [tempus] : []) layers.push({ key: l });
    // Octave de Pâques et 2 novembre : pas de premières vêpres. Jeudi saint : le matin relève de `holy_thursday`.
    if (hour === 'vesperae1' && /^easter_[a-z]+$|^commemoration_of_all/.test(d.id)) continue;
    if (d.id === 'thursday_of_the_lords_supper' && hour !== 'vesperae2' && hour !== 'completorium') continue;
    if (d.id === 'holy_thursday' && (hour === 'vesperae2' || hour === 'completorium')) continue;
    // Un hymne propre au temps l'emporte sur celui du psautier ; le psautier sert au temps ordinaire.
    const list = assemble(hour, layers, d, profile);
    // Soir occupé par les premières vêpres du lendemain (samedis, 24 et 31 décembre) : rien de propre à donner.
    if (hour === 'vesperae2' && !(list.some((e) => e.type === 'lectio-brevis') && list.some((e) => e.type === 'psalmus'))) continue;
    // L'oraison propre, imprimée à une seule heure, l'emporte sur celle du commun ou de la férie.
    if (!MINOR.has(hour) && hour !== 'invitatorium' && hour !== 'completorium' && main.length && !(/^per-annum\/\d+\/(feria|sabbatum)/.test(main[0]) && hour !== 'lectionis')) {
      const own = ['laudes', 'lectionis', 'vesperae2', 'vesperae'].map((h) => cells(main[0], h).filter((c) => c.cat === 'oratio')).find((x) => x.length);
      if (own && !list.some((e) => e.type === 'oratio' && e.from.key === main[0])) {
        const at = list.findIndex((e) => e.type === 'oratio'), kept = list.filter((e) => e.type !== 'oratio');
        list.splice(0, list.length, ...kept.slice(0, at < 0 ? kept.length : at), ...own.map((c) => c.e));
      }
    }
    if (list.length) office.hours[hour] = list;
    for (const l of layers) if (hours[l.key] && !office.keys.includes(l.key)) office.keys.push(l.key);
  }
  // L'oraison du jour n'est parfois imprimée qu'à laudes : elle vaut pour les autres heures qui n'en ont pas.
  const prayer = (office.hours.laudes ?? []).filter((e) => e.type === 'oratio');
  for (const hour of ['lectionis', 'tertia', 'sexta', 'nona', 'vesperae1', 'vesperae2'] as Hour[]) {
    const l = office.hours[hour];
    if (!l || l.some((e) => e.type === 'oratio')) continue;
    // Mémoires : aux petites heures, rien du saint — l'oraison est celle de la férie (PGLH 236).
    if (MINOR.has(hour) && ferial && !reduced) {
      const list = assemble('laudes', [{ key: ft!.office }, ...(ft!.also ?? []).map((key) => ({ key }))], d, profile).filter((e) => e.type === 'oratio');
      l.push(...(list.length ? list : prayer));
    } else l.push(...prayer);
  }
  // Consignes du livre pour ce jour (data/rubrics.json) : par identifiant romcal ou par clé de l'office.
  const notes: Partial<Record<Hour, string>> = {};
  const keys = [proper, ...main];
  for (const n of rubrics.notes) if (n.days?.includes(d.id) || n.keys?.some((k) => keys.includes(k))) notes[n.hour] = n.code;
  if (Object.keys(notes).length) office.notes = notes;
  for (const [h, l] of Object.entries(office.hours) as [Hour, ResolvedElement[]][]) {
    for (let i = 0; i < l.length; i++) if (l[i].type === 'psalmus' || l[i].type === 'canticum') {
      // Psaume divisé : l'usage est un Gloria Patri après chaque partie, mais on peut ne le dire qu'à la fin du psaume (PGLH 124).
      const num = (e?: ResolvedElement) => /^Ps (\d+)/.exec(e?.ref ?? '')?.[1];
      const next = l.slice(i + 1).find((e) => e.type === 'psalmus' || e.type === 'canticum');
      const more = num(l[i]) !== undefined && num(l[i]) === num(next);
      l[i] = { ...l[i], doxologia: l[i].doxologia ?? 'gloria-patri', ...(more && { doxologiaAdLibitum: true }) };
    }
    const gc = GOSPEL_CANTICLE[h as keyof typeof GOSPEL_CANTICLE];
    let at = l.map((e) => e.type).lastIndexOf('antiphona-evangelica');
    if (gc && l.length) {
      if (at < 0) at = l.findIndex((e) => e.type === 'preces' || e.type === 'oratio') - 1;
      l.splice(at + 1, 0, { type: 'canticum-evangelicum', name: gc.name, ref: gc.ref, doxologia: 'gloria-patri', from: { key: 'ordinarium', hour: h, index: -1 } });
    }
  }
  return office;
}
/** Tout ce que l'ordo donne pour une célébration de romcal. */
export function ordoOf(d: RomcalDay, opt?: OrdoOptions): DayOrdo {
  return { date: d.date, id: d.id, rank: d.rank, sundayCycle: sundayLetter(d), weekdayCycle: weekdayNumber(d), masses: massesOf(d), prefaces: prefacesOf(d), propers: propersOf(d), office: officeOf(d, opt) };
}
/** Applique `ordoOf` à un calendrier entier ; plusieurs entrées par date si romcal propose plusieurs célébrations. */
export function ordoCalendar(cal: RomcalCalendar, opt?: OrdoOptions): Record<string, DayOrdo[]> {
  return Object.fromEntries(Object.entries(cal).map(([k, l]) => [k, l.map((d) => ordoOf(d, opt))]));
}
const rankOf = (d: RomcalDay) => +(/\d+$/.exec(d.precedence)?.[0] ?? 13);
const hasFirstVespers = (d: RomcalDay) => d.calendar.dayOfWeek === 0 || d.rank === 'SOLEMNITY';
/** Vêpres du soir : celles du jour, ou les premières vêpres du lendemain s'il l'emporte. */
export function vespersOf(today: RomcalDay, tomorrow?: RomcalDay, opt?: OrdoOptions): { of: string; hour: 'vesperae1' | 'vesperae2'; elements: ResolvedElement[] } {
  const next = tomorrow && hasFirstVespers(tomorrow) && rankOf(tomorrow) < rankOf(today);
  const d = next ? tomorrow! : today, hour = next ? 'vesperae1' : 'vesperae2';
  return { of: d.id, hour, elements: officeOf(d, opt).hours[hour] ?? [] };
}
export type { OfficeElement };
/** Texte libre de droits d'une antienne : seulement si elle est mot pour mot dans la Vulgate. */
export function publicTextOf(e: ResolvedElement): string | undefined {
  return vulgateAntiphons[`${e.from.key}|${e.from.hour}|${e.from.index}`];
}
