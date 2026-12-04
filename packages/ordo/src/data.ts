import type { Hour, OfficeEntry, Reading, Slot } from './types.js';
// @ts-ignore JSON importé tel quel
import lec from '../data/lectionary.json' with { type: 'json' };
// @ts-ignore
import met from '../data/lectionary.meta.json' with { type: 'json' };
// @ts-ignore
import hrs from '../data/hours.json' with { type: 'json' };
// @ts-ignore
import san from '../data/sanctoral.json' with { type: 'json' };
// @ts-ignore
import hym from '../data/hymns.json' with { type: 'json' };
// @ts-ignore
import pat from '../data/patristic.json' with { type: 'json' };
// @ts-ignore
import pre from '../data/prefaces.json' with { type: 'json' };
// @ts-ignore
import pro from '../data/propers.json' with { type: 'json' };
// @ts-ignore
import rub from '../data/rubrics.json' with { type: 'json' };
// @ts-ignore
import ant from '../data/antiphons.vulgate.json' with { type: 'json' };
export interface HymnEntry { incipit: string; uses: string[]; stanzas?: number; doxology?: boolean; variableStanzas?: string[] }
export interface PatristicEntry { author?: string; source?: string; incipit: string; uses: string[] }
export const hymns = hym as unknown as Record<string, HymnEntry>;
export const patristic = pat as unknown as Record<string, PatristicEntry>;
/** Antiennes identiques, mot pour mot, à la Vulgate : `clé|heure|index` → texte. */
export const vulgateAntiphons = ant as unknown as Record<string, string>;
export interface SanctoralEntry { mass?: string; hours?: string; vigil?: string; proper?: Slot[]; massSee?: string[] }
export const lectionary = lec as unknown as Record<string, Reading[]>;
export const lectionaryMeta = met as unknown as Record<string, { section?: string; see?: string[]; alleluiaFrom?: { olm: string; item: number } }>;
export const hours = hrs as unknown as Record<string, OfficeEntry>;
export const sanctoral = san as unknown as Record<string, SanctoralEntry>;
/** Préfaces du Missel romain (2008) : titre et page de chacune, et celles que prévoit chaque messe (clé de l'office). */
export const prefaceData = pre as unknown as { source: string; prefaces: Record<string, { title: string; page: number; pageFr?: number }>; masses: Record<string, string[]> };
/** Consignes du livre (rubriques) : notes montrées avec l'office, et ce que la bibliothèque fait de chaque sorte de consigne. */
export interface RubricNote { code: string; days?: string[]; keys?: string[]; hour: Hour; source: string; la: string }
export interface RubricPattern { match: string; status: 'applied' | 'note' | 'text' | 'todo'; rule: string }
export const rubrics = rub as unknown as { notes: RubricNote[]; patterns: RubricPattern[] };
/** Prières propres de la messe (Missale Romanum, 2008) : clé de l'office → messe (« », « in-nocte »…) → parties présentes et références des antiennes. */
export interface MissalMass { introitus?: string[]; communio?: string[]; parts?: string[] }
export const properData = pro as unknown as { source: string; masses: Record<string, Record<string, MissalMass>>; communia: Record<string, string[]>; pagesFr: Record<string, number> };
