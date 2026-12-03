import type { Commune, RomcalDay } from './types.js';
/** Ce que l'on sait du saint, pour choisir entre « pro papa », « pro episcopo »… */
export interface Profile { known: boolean; plural: boolean; female?: boolean; pope: boolean; bishop: boolean; priest: boolean; pastor: boolean; martyr: boolean; virgin: boolean; religious: boolean; abbot: boolean; mercy: boolean; educator: boolean; missionary: boolean }
const FEMALE = new Set(['perpetua_of_carthage_and_felicity_of_carthage_martyrs', 'mary_magdalene', 'monica_of_hippo', 'elizabeth_of_portugal', 'margaret_of_scotland']);
export function profileOf(d: RomcalDay, communia: Commune[]): Profile {
  const t = new Set(d.titles ?? []), has = (c: string) => communia.some((x) => x.commune === c), pro = (p: string) => communia.some((x) => x.pro === p);
  const virgin = t.has('VIRGIN') || has('virginum'), pope = t.has('POPE') || pro('pro-papa'), bishop = t.has('BISHOP') || pro('pro-episcopo');
  const religious = t.has('RELIGIOUS') || t.has('ABBOT') || t.has('ABBESS') || t.has('MONK') || pro('religiosorum');
  const female = virgin || t.has('ABBESS') || t.has('QUEEN') || has('sanctarum-mulierum') || FEMALE.has(d.id);
  return {
    known: (d.martyrology?.length ?? 0) > 0, plural: (d.martyrology?.length ?? 0) > 1 || /_and_companions|_founders/.test(d.id), female, pope, bishop: bishop && !pope,
    priest: (t.has('PRIEST') || pro('pro-presbytero')) && !bishop && !pope, pastor: pope || bishop || t.has('PRIEST') || has('pastorum'), martyr: t.has('MARTYR') || t.has('THE_FIRST_MARTYR'), virgin,
    religious, abbot: t.has('ABBOT') || t.has('ABBESS'), mercy: pro('operum-misericordiae'), educator: pro('educatorum'), missionary: pro('pro-missionario'),
  };
}
/** Note d'une variante pour ce saint : `false` = ne convient pas ; sinon plus c'est grand, mieux elle convient. `undefined` = libre. */
export function suits(when: string, p: Profile): number | false | undefined {
  const w = when.replace(/^(vel-alia-|vel-)(?=pro-)/, '');
  if (/^vel/.test(w)) return undefined;
  if (!w.startsWith('pro-')) return undefined;
  if (/defunct/.test(w)) return false;
  if (!p.known) return undefined;
  const yes = (b: boolean, n = 2): number | false => (b ? n : false), one = !p.plural, f = !!p.female;
  switch (w) {
    case 'pro-papa': return yes(p.pope, 3);
    case 'pro-episcopo': return yes(p.bishop, 3);
    case 'pro-presbytero': return yes(p.priest, 3);
    case 'pro-papa-vel-episcopo': return yes(p.pope || p.bishop, 3);
    case 'pro-missionario': return p.missionary ? 4 : p.pastor && !p.pope ? undefined : false;
    case 'pro-fundatore-ecclesiae': return p.pastor && !p.pope ? undefined : false;
    case 'pro-pastore': return yes(p.pastor, 2);
    case 'pro-uno-pastore': return yes(one, 2);
    case 'pro-pluribus-pastoribus': return yes(p.plural, 4);
    case 'pro-pluribus': case 'pro-pluribus-sanctis': case 'pro-pluribus-virginibus': case 'pro-martyribus': return yes(p.plural, 3);
    case 'pro-pluribus-sanctis-mulieribus': case 'pro-sanctis-mulieribus': return yes(p.plural && f, 3);
    case 'pro-sanctis-viris': return yes(p.plural && !f, 3);
    case 'pro-uno-martyre': return yes(one && !f, 3);
    case 'pro-una-martyre': return yes(one && f, 3);
    case 'pro-virgine-et-martyre': case 'pro-martyre-virgine': return yes(one && p.virgin && p.martyr, 4);
    case 'pro-martyribus-virginibus': return yes(p.plural && p.virgin && p.martyr, 4);
    case 'pro-virgine': return yes(one && p.virgin, 3);
    case 'pro-una-virgine': return yes(one && p.virgin, 3);
    case 'pro-uno-sancto': return yes(one && !f, 2);
    case 'pro-una-sancta': case 'pro-una-sancta-muliere': case 'pro-sancta-muliere': return yes(one && f && !p.virgin, 2);
    case 'pro-uno': return yes(one && !f, 2);
    case 'pro-una': return yes(one && f, 2);
    case 'pro-religioso': return yes(p.religious && !f, 3);
    case 'pro-religiosa': return yes(p.religious && f, 3);
    case 'pro-moniali': return p.religious && f ? undefined : false;
    case 'pro-abbate': return yes(p.abbot, 4);
    case 'pro-educatore': return yes(p.educator && !f, 3);
    case 'pro-educatrice': return yes(p.educator && f, 3);
    case 'pro-sancto-qui-opera-misericordiae-exercuit': return yes(p.mercy && !f, 3);
    case 'pro-sancta-quae-opera-misericordiae-exercuit': return yes(p.mercy && f, 3);
    case 'pro-sancto-qui-in-matrimonio-vixit': return p.pastor || p.religious || p.virgin ? false : undefined;
  }
  return undefined;
}
