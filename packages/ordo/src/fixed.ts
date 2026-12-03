import type { Hour } from './types.js';
/** Parties fixes et très anciennes de l'office (domaine public). */
export const GLORIA_PATRI = {
  la: 'Glória Patri, et Fílio, et Spirítui Sancto. Sicut erat in princípio, et nunc et semper, et in sǽcula sæculórum. Amen.',
  en: 'Glory to the Father, and to the Son, and to the Holy Spirit: as it was in the beginning, is now, and will be for ever. Amen.',
  fr: 'Gloire au Père, et au Fils, et au Saint-Esprit, au Dieu qui est, qui était, et qui vient, pour les siècles des siècles. Amen.',
} as const;
/** Cantiques évangéliques : tous trois se terminent par la doxologie. */
export const GOSPEL_CANTICLE = {
  laudes: { name: 'Benedictus', ref: 'Lc 1, 68-79' },
  vesperae1: { name: 'Magnificat', ref: 'Lc 1, 46-55' },
  vesperae2: { name: 'Magnificat', ref: 'Lc 1, 46-55' },
  completorium: { name: 'Nunc dimittis', ref: 'Lc 2, 29-32' },
} as const;
export type ConclusionFamily = 'per-filium' | 'qui-tecum' | 'qui-vivis';
export type Lang = 'la' | 'en' | 'fr';
/** Conclusions des oraisons : longue aux grandes heures, courte aux petites heures et à complies (PGLH 200). */
export const CONCLUSIONS: Record<ConclusionFamily, Record<'long' | 'short', Record<Lang, string>>> = {
  'per-filium': {
    long: {
      la: 'Per Dóminum nostrum Iesum Christum, Fílium tuum, qui tecum vivit et regnat in unitáte Spíritus Sancti, Deus, per ómnia sǽcula sæculórum.',
      en: 'Through our Lord Jesus Christ, your Son, who lives and reigns with you in the unity of the Holy Spirit, God, for ever and ever.',
      fr: 'Par Jésus Christ, ton Fils, notre Seigneur, qui vit et règne avec toi dans l’unité du Saint-Esprit, Dieu, pour les siècles des siècles.',
    },
    short: { la: 'Per Christum Dóminum nostrum.', en: 'Through Christ our Lord.', fr: 'Par Jésus, le Christ, notre Seigneur.' },
  },
  'qui-tecum': {
    long: {
      la: 'Qui tecum vivit et regnat in unitáte Spíritus Sancti, Deus, per ómnia sǽcula sæculórum.',
      en: 'Who lives and reigns with you in the unity of the Holy Spirit, God, for ever and ever.',
      fr: 'Lui qui vit et règne avec toi dans l’unité du Saint-Esprit, Dieu, pour les siècles des siècles.',
    },
    short: { la: 'Qui vivit et regnat in sǽcula sæculórum.', en: 'Who lives and reigns for ever and ever.', fr: 'Lui qui vit et règne pour les siècles des siècles.' },
  },
  'qui-vivis': {
    long: {
      la: 'Qui vivis et regnas cum Deo Patre in unitáte Spíritus Sancti, Deus, per ómnia sǽcula sæculórum.',
      en: 'Who live and reign with God the Father in the unity of the Holy Spirit, God, for ever and ever.',
      fr: 'Toi qui vis et règnes avec le Père dans l’unité du Saint-Esprit, Dieu, pour les siècles des siècles.',
    },
    short: { la: 'Qui vivis et regnas in sǽcula sæculórum.', en: 'Who live and reign for ever and ever.', fr: 'Toi qui vis et règnes pour les siècles des siècles.' },
  },
};
const LONG = new Set<Hour>(['lectionis', 'laudes', 'vesperae1', 'vesperae2']);
export function conclusionOf(family: ConclusionFamily, hour: Hour, lang: Lang = 'la'): string {
  return CONCLUSIONS[family][LONG.has(hour) ? 'long' : 'short'][lang];
}
