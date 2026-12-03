import type { RomcalDay } from './types.js';
/** Jours de la semaine, forme liturgique latine (feria-2 = lundi). Seul endroit à changer pour d'autres identifiants. */
export const LDAY = ['dominica', 'feria-2', 'feria-3', 'feria-4', 'feria-5', 'feria-6', 'sabbatum'] as const;
const DOW: Record<string, number> = { sunday: 0, monday: 1, tuesday: 2, wednesday: 3, thursday: 4, friday: 5, saturday: 6 };
const p2 = (n: number) => String(n).padStart(2, '0');
const year = (d: RomcalDay): number => ({ A: 0, B: 1, C: 2 })[sundayLetter(d)];
export const sundayLetter = (d: RomcalDay) => (d.cycles.sundayCycle ?? 'YEAR_A').slice(-1) as 'A' | 'B' | 'C';
export const weekdayNumber = (d: RomcalDay) => (d.cycles.weekdayCycle === 'YEAR_2' ? 'II' : 'I') as 'I' | 'II';
export interface TemporalKeys {
  /** Numéro OLM de la messe du jour. */
  mass: string;
  /** Autres messes du même jour. */
  more?: { kind: 'vigilia' | 'nocte' | 'aurora' | 'chrismatis' | 'processio' | 'ad-libitum'; olm: string }[];
  /** Clé de l'office propre. */
  office: string;
  /** Pour l'Avent privilégié un dimanche, seconde clé (antiennes « O »). */
  extra?: string;
  /** Clés consultées ensuite. */
  also?: string[];
}
/** Traduit un identifiant romcal du temporal en numéro OLM et en clé d'office ; `undefined` si ce n'est pas du temporal. */
export function temporalKeys(d: RomcalDay): TemporalKeys | undefined {
  const { id } = d, y = year(d);
  const dow = d.calendar.dayOfWeek, day = LDAY[dow], md = d.date.slice(5);
  let m: RegExpExecArray | null;
  if ((m = /^advent_(\d)_(\w+)$/.exec(id))) {
    const w = +m[1], k = DOW[m[2]];
    const r: TemporalKeys = { mass: k ? `${175 + 6 * (w - 1) + k - 1}` : `${1 + 3 * (w - 1) + y}`, office: `adventus/${w}/${LDAY[k]}` };
    if (!k && md >= '12-17') r.extra = `adventus/${md}`;
    return r;
  }
  if ((m = /^advent_december_(\d\d)$/.exec(id))) return { mass: `${193 + +m[1] - 17}`, office: `adventus/12-${m[1]}` };
  if ((m = /^christmas_octave_day_(\d)$/.exec(id))) return { mass: `${202 + +m[1] - 5}`, office: `nativitas/12-${24 + +m[1]}` };
  if ((m = /^christmas_time_january_(\d)$/.exec(id))) return { mass: `${205 + +m[1] - 2}`, office: `nativitas/01-${p2(+m[1])}` };
  if ((m = /^(\w+)_after_epiphany$/.exec(id)) && DOW[m[1]]) return { mass: `${211 + DOW[m[1]]}`, office: `epiphania/${LDAY[DOW[m[1]]]}` };
  if ((m = /^(\w+)_after_ash_wednesday$/.exec(id))) return { mass: `${220 + DOW[m[1]] - 4}`, office: `quadragesima/cineres/${LDAY[DOW[m[1]]]}` };
  if ((m = /^lent_(\d)_(\w+)$/.exec(id))) {
    const w = +m[1], k = DOW[m[2]];
    if (!k) return { mass: `${22 + 3 * (w - 1) + y}`, office: `quadragesima/${w}/dominica` };
    const r: TemporalKeys = { mass: `${[224, 230, 237, 244, 251][w - 1] + k - 1}`, office: `quadragesima/${w}/${LDAY[k]}` };
    if (w >= 3) r.more = [{ kind: 'ad-libitum', olm: `${[236, 243, 250][w - 3]}` }];
    return r;
  }
  if ((m = /^easter_time_(\d)_(\w+)$/.exec(id))) {
    const w = +m[1], k = DOW[m[2]];
    if (w === 6 && k === 4) return { mass: '294', office: 'pascha/6/feria-5', also: ['pascha/6/feria-6'] };
    return { mass: k ? `${261 + 6 * (w - 1) + k - 1}` : w === 7 ? `${59 + y}` : `${43 + 3 * (w - 2) + y}`, office: `pascha/${w}/${LDAY[k]}` };
  }
  if ((m = /^easter_(\w+)$/.exec(id)) && DOW[m[1]]) return { mass: `${260 + DOW[m[1]]}`, office: `pascha/1/${LDAY[DOW[m[1]]]}` };
  if ((m = /^ordinary_time_(\d+)_(\w+)$/.exec(id))) {
    const w = +m[1], k = DOW[m[2]];
    return { mass: k ? `${305 + 6 * (w - 1) + k - 1}` : `${64 + 3 * (w - 2) + y}`, office: `per-annum/${w}/${LDAY[k]}` };
  }
  if ((m = /^holy_(monday|tuesday|wednesday)$/.exec(id))) return { mass: `${256 + DOW[m[1]]}`, office: `quadragesima/hebdomada-sancta/${day}` };
  switch (id) {
    case 'nativity_of_the_lord': return { mass: '16', more: [{ kind: 'vigilia', olm: '13' }, { kind: 'nocte', olm: '14' }, { kind: 'aurora', olm: '15' }], office: 'nativitas/12-25' };
    case 'stephen_the_first_martyr': return { mass: '696', office: 'sancti/1/12-26', also: ['nativitas/12-26'] };
    case 'john_apostle': return { mass: '697', office: 'sancti/1/12-27', also: ['nativitas/12-27'] };
    case 'holy_innocents_martyrs': return { mass: '698', office: 'sancti/1/12-28', also: ['nativitas/12-28'] };
    case 'holy_family_of_jesus_mary_and_joseph': return { mass: '17', office: 'nativitas/sancta-familia' };
    case 'mary_mother_of_god': return { mass: '18', office: 'nativitas/01-01/2' };
    case 'second_sunday_after_christmas': return { mass: '19', office: 'nativitas/dominica-2', also: [`nativitas/${md}`] };
    case 'epiphany_of_the_lord': return { mass: '20', office: 'epiphania/sollemnitas' };
    case 'baptism_of_the_lord': return { mass: '21', office: 'epiphania/baptisma-domini' };
    case 'ash_wednesday': return { mass: '219', office: 'quadragesima/cineres/feria-4' };
    case 'palm_sunday_of_the_passion_of_the_lord': return { mass: '38', more: [{ kind: 'processio', olm: '37' }], office: 'quadragesima/hebdomada-sancta/dominica' };
    case 'holy_thursday': return { mass: '260', office: 'quadragesima/hebdomada-sancta/feria-5' };
    case 'thursday_of_the_lords_supper': return { mass: '39', more: [{ kind: 'chrismatis', olm: '260' }], office: 'triduum/feria-5' };
    case 'friday_of_the_passion_of_the_lord': return { mass: '40', office: 'triduum/feria-6' };
    case 'holy_saturday': return { mass: '', office: 'triduum/sabbatum' };
    case 'easter_sunday': return { mass: '42', more: [{ kind: 'vigilia', olm: '41' }], office: 'pascha/1/dominica' };
    case 'divine_mercy_sunday': return { mass: `${43 + y}`, office: 'pascha/2/dominica', also: ['pascha/1/dominica'] };
    case 'ascension_of_the_lord': return { mass: '58', office: 'pascha/ascensio' };
    case 'pentecost_sunday': return { mass: '63', more: [{ kind: 'vigilia', olm: '62' }], office: 'pascha/pentecostes' };
    case 'most_holy_trinity': return { mass: `${164 + y}`, office: 'per-annum/trinitas' };
    case 'most_holy_body_and_blood_of_christ': return { mass: `${167 + y}`, office: 'per-annum/corpus-christi' };
    case 'most_sacred_heart_of_jesus': return { mass: `${170 + y}`, office: 'per-annum/cor-iesu' };
    case 'sunday_of_the_word_of_god': return { mass: `${67 + y}`, office: 'per-annum/3/dominica' };
    case 'our_lord_jesus_christ_king_of_the_universe': return { mass: `${160 + y}`, office: 'per-annum/34/dominica' };
  }
  return undefined;
}
/** Volume de la Liturgia Horarum (editio typica altera) en usage ce jour. */
export function volume(d: RomcalDay): 1 | 2 | 3 | 4 {
  const s = d.seasons[0] ?? '';
  if (s === 'ADVENT' || s === 'CHRISTMAS_TIME') return 1;
  if (s === 'LENT' || s === 'PASCHAL_TRIDUUM' || s === 'EASTER_TIME') return 2;
  return d.calendar.weekOfSeason <= 17 ? 3 : 4;
}
/** « Tempus » dont viennent hymnes et invitatoires communs. */
export function tempusKey(d: RomcalDay): string | undefined {
  const s = d.seasons[0], md = d.date.slice(5), { id } = d;
  if (s === 'ADVENT') return md >= '12-17' && md <= '12-24' ? 'tempus/adventus-2' : 'tempus/adventus-1';
  if (s === 'CHRISTMAS_TIME') return id === 'epiphany_of_the_lord' || id.endsWith('after_epiphany') || id === 'baptism_of_the_lord' ? 'tempus/nativitas-2' : 'tempus/nativitas-1';
  if (s === 'LENT') return d.calendar.weekOfSeason >= 6 || id.startsWith('holy_') || id.startsWith('palm_') ? 'tempus/quadragesima-2' : 'tempus/quadragesima-1';
  if (s === 'EASTER_TIME') return d.calendar.weekOfSeason === 7 || (d.calendar.weekOfSeason === 6 && d.calendar.dayOfWeek >= 4) ? 'tempus/pascha-2' : 'tempus/pascha-1';
  return undefined;
}
/** Communs de romcal → communs de la Liturgia Horarum. */
export const ROMCAL_COMMONS: Record<string, { commune: string; pro?: string }> = {
  DedicationAnniversaryInside: { commune: 'dedicationis' }, DedicationAnniversaryOutside: { commune: 'dedicationis' },
  BlessedVirginMary: { commune: 'beatae-mariae' }, Apostles: { commune: 'apostolorum' },
  Martyrs: { commune: 'martyrum' }, MissionaryMartyrs: { commune: 'martyrum' }, VirginMartyrs: { commune: 'virginum' },
  Pastors: { commune: 'pastorum' }, PopeOrBishop: { commune: 'pastorum' }, Pope: { commune: 'pastorum', pro: 'pro-papa' }, Bishops: { commune: 'pastorum', pro: 'pro-episcopo' }, Missionaries: { commune: 'pastorum', pro: 'pro-missionario' },
  DoctorsOfTheChurch: { commune: 'doctorum' }, Virgins: { commune: 'virginum' }, HolyWomen: { commune: 'sanctarum-mulierum' },
  Saints: { commune: 'sanctorum-virorum' }, Abbots: { commune: 'sanctorum-virorum', pro: 'religiosorum' }, Monks: { commune: 'sanctorum-virorum', pro: 'religiosorum' }, Nuns: { commune: 'sanctarum-mulierum', pro: 'religiosorum' }, Religious: { commune: 'sanctorum-virorum', pro: 'religiosorum' },
  MercyWorkers: { commune: 'sanctorum-virorum', pro: 'operum-misericordiae' }, Educators: { commune: 'sanctorum-virorum', pro: 'educatorum' },
};
/** Communs de la LH → premier et dernier numéros du commun de l'OLM. */
export const OLM_COMMONS: Record<string, [number, number]> = {
  dedicationis: [701, 706], 'beatae-mariae': [707, 712], 'sanctae-mariae-in-sabbato': [707, 712], martyrum: [713, 718], 'unius-martyris': [713, 718],
  pastorum: [719, 724], doctorum: [725, 730], virginum: [731, 736], 'sanctorum-virorum': [737, 742], 'sanctarum-mulierum': [737, 742], religiosorum: [737, 742], 'operum-misericordiae': [737, 742], educatorum: [737, 742],
};
