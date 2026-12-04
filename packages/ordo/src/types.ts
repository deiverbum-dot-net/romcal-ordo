/** Sous-ensemble structurel d'un `LiturgicalDay` de romcal 3 : aucune dépendance à l'exécution. */
export interface RomcalDay {
  id: string;
  date: string;
  rank: string;
  precedence: string;
  seasons: readonly string[];
  commonsDef?: readonly string[];
  titles?: readonly string[];
  martyrology?: readonly unknown[];
  isOptional?: boolean;
  calendar: { weekOfSeason: number; dayOfWeek: number };
  cycles: { sundayCycle?: string; weekdayCycle?: string; psalterWeek?: string };
  /** Férie du jour, fournie par romcal quand une mémoire est célébrée. */
  weekday?: RomcalDay;
}
export type RomcalCalendar = Record<string, RomcalDay[]>;

export type Slot = 'lectio-1' | 'lectio-2' | 'lectio-vt' | 'lectio-nt' | 'psalmus' | 'alleluia' | 'evangelium';

/** Référence d'une péricope, notation de l'Ordo Lectionum Missae (psaumes : numérotation de la Vulgate). */
export interface Reading {
  slot: Slot;
  ref: string;
  /** Forme brève permise. */
  short?: string;
  /** Alternative (« vel ») à la lecture précédente de même `slot`. */
  alt?: boolean;
  /** S'ajoute à la lecture précédente. */
  and?: boolean;
  /** Rang dans une liste au choix (communs, messes rituelles et votives). */
  item?: number;
  /** Étape (veillée pascale, veillée de Pentecôte). */
  step?: number;
  /** Année fériale (I, II) ou, dans certains formulaires, dominicale (A, B, C). */
  year?: 'I' | 'II' | 'A' | 'B' | 'C';
  /** Année dominicale. */
  sundayYear?: 'A' | 'B' | 'C';
  /** `false` : non confirmée par un second contrôle. */
  verified?: false;
}
export type MassKind = 'dies' | 'vigilia' | 'nocte' | 'aurora' | 'chrismatis' | 'processio' | 'feria' | 'sanctus' | 'commune' | 'ad-libitum';
export interface Mass {
  kind: MassKind;
  /** Numéro de l'OLM (« 586 », « 510bis »). */
  olm: string;
  readings: Reading[];
  /** Emplacements où la lecture propre remplace celle de la férie. */
  proper?: Slot[];
  /** Renvois : autres formulaires où choisir. */
  see?: string[];
  /** Alléluia sans référence biblique : pris à ce rang d'une liste des communs. */
  alleluiaFrom?: { olm: string; item: number };
}
export type Hour = 'invitatorium' | 'lectionis' | 'laudes' | 'tertia' | 'sexta' | 'nona' | 'vesperae1' | 'vesperae2' | 'completorium';
export interface OfficeElement {
  type: string;
  ref?: string;
  psalm?: string;
  verses?: string;
  part?: string;
  n?: number | string;
  incipit?: string;
  author?: string;
  source?: string;
  /** Condition d'emploi d'une variante (« pro-papa », « tempore-paschali »). */
  when?: string;
  alt?: boolean;
  /** Hymne non imprimé ici : c'est celui du temps liturgique. */
  fromSeason?: boolean;
  /** Antienne dite à la place du répons bref (Triduum, octave de Pâques). */
  loco?: boolean;
  /** Oraison : à qui elle s'adresse. */
  ad?: 'pater' | 'filius' | 'spiritus';
  /** Oraison : famille de conclusion (voir `conclusionOf`). */
  conclusio?: 'per-filium' | 'qui-tecum' | 'qui-vivis';
  /** Psaume ou cantique : `gloria-patri`, ou `propria` si le cantique porte sa propre doxologie. */
  doxologia?: 'gloria-patri' | 'propria';
  /** Vrai si le psaume continue juste après : le Gloria Patri est d'usage ici, mais facultatif. */
  doxologiaAdLibitum?: boolean;
  name?: string;
}
/** Élément résolu : `from` dit où il se trouve dans hours.json (et dans hours.texts.json). */
export interface ResolvedElement extends OfficeElement {
  from: { key: string; hour: string; index: number };
  /** Présent s'il y a un choix : `default` = proposé d'office, `option` = autre possibilité permise. `tag` dit laquelle. */
  choice?: { status: 'default' | 'option'; tag: string; group: string };
}
/** Autre façon permise de célébrer l'office : `officeOf(jour, option.options)`. */
export interface OfficeOption { tag: string; options: OrdoOptions }
export interface Commune { commune: string; pro?: string; et?: boolean }
export interface OfficeEntry { volume: number; page: number; commune?: Commune[]; hours: Record<string, OfficeElement[]> }
export interface Office {
  /** Consignes du livre pour une heure (« cum-populo », « tantum-qui-vigiliae-paschali-non-intersunt »). */
  notes?: Partial<Record<Hour, string>>;
  /** Clés de hours.json consultées, de la plus propre à la plus générale. */
  keys: string[];
  volume: 1 | 2 | 3 | 4;
  psalterWeek: 1 | 2 | 3 | 4;
  communia: Commune[];
  /** Commun utilisé. */
  commune?: string;
  /** Autres communs permis, ou la férie. */
  options: OfficeOption[];
  /** Temps pascal : décide des « (T. P. allelúia) ». */
  paschal: boolean;
  hours: Partial<Record<Hour, ResolvedElement[]>>;
  /** Mémoire réduite à une commémoration (17-31 décembre, Carême) : éléments propres facultatifs. */
  commemoratio?: string;
}
export interface DayOrdo {
  date: string;
  id: string;
  rank: string;
  sundayCycle: 'A' | 'B' | 'C';
  weekdayCycle: 'I' | 'II';
  masses: Mass[];
  /** Préfaces possibles à la messe du jour (identifiants de `data/prefaces.json`), la première par défaut. Vide : pas de messe. */
  prefaces: string[];
  /** Prières propres de la messe : où trouver chacune dans le Missel. Vide : pas de messe. */
  propers: MassPropers[];
  office: Office;
}
export interface OrdoOptions {
  /** Aux mémoires, ce que le propre ne donne pas vient du commun ou de la férie (PGLH 235). Défaut : « commune ». */
  memorialSource?: 'commune' | 'feria';
  /** Précise le commun (« religiosorum », « pro-papa »). */
  pro?: string;
  /** Sainte Marie le samedi (samedis fériés du temps ordinaire). */
  saturdayMary?: boolean;
  /** Commun à utiliser, parmi ceux que le livre permet (« doctorum »). Défaut : le premier nommé. */
  commune?: string;
}
/** Une prière de la messe et l'endroit où elle est imprimée dans le Missel. */
export interface ProperRef {
  /** introitus, collecta, super-oblata, communio, post-communionem, super-populum. */
  part: string;
  /** Clé de la messe dans `data/propers.json` (celle de l'office : « adventus/1/dominica », « sancti/12-03 »). */
  key: string;
  /** Messe de ce jour, quand il y en a plusieurs (« in-nocte ») ; sinon « ». */
  mass: string;
  /** Nom de la partie dans les données, s'il diffère (« collecta-post-epiphaniam »). */
  name?: string;
  /** Antiennes : références bibliques, une par antienne au choix (« » : pas de référence imprimée). */
  refs?: string[];
}
/** Les prières d'une messe du jour. */
export interface MassPropers {
  mass: string;
  parts: ProperRef[];
  /** Saints : les communs que le Missel permet (clés de `data/propers.json`) ; le premier complète `parts`. */
  communia?: string[];
}
