import type { OfficeEntry, Reading, Slot } from './types.js';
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
