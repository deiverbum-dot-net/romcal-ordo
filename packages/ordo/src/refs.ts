/** Abréviations latines de l'OLM → code OSIS en minuscules. */
export const BOOKS: Record<string, string> = Object.fromEntries(
  ('Gen gen|Ex exod|Lev lev|Num num|Deut deut|Ios josh|Iudc judg|Ruth ruth|1 Sam 1sam|2 Sam 2sam|1 Reg 1kgs|2 Reg 2kgs|1 Par 1chr|2 Par 2chr|Esd ezra|Ezr ezra|Neh neh|Tob tob|Iudt jdt|Est esth|1 Mac 1macc|2 Mac 2macc|1 Mach 1macc|2 Mach 2macc|Iob job|Ps ps|Prov prov|Eccle eccl|Cant song|Sap wis|Eccli sir|Sir sir|Is isa|Ier jer|Lam lam|Bar bar|Ez ezek|Dan dan|Os hos|Ioel joel|Am amos|Abd obad|Ion jonah|Mic mic|Nah nah|Hab hab|Soph zeph|Agg hag|Zac zech|Zach zech|Mal mal|Mt matt|Mc mark|Lc luke|Io john|Act acts|Rom rom|1 Cor 1cor|2 Cor 2cor|Gal gal|Eph eph|Phil phil|Col col|1 Thess 1thess|2 Thess 2thess|1 Tim 1tim|2 Tim 2tim|Tit titus|Philm phlm|Philem phlm|Mich mic|Phm phlm|Hebr heb|Heb heb|Iac jas|1 Petr 1pet|2 Petr 2pet|1 Io 1john|2 Io 2john|3 Io 3john|Iudae jude|Iud jude|Ap rev')
    .split('|').map((x) => { const i = x.lastIndexOf(' '); return [x.slice(0, i), x.slice(i + 1)]; }),
);
/** Fin de psaume, quand la référence vise le psaume entier. */
export const PSALM_END = 999;
export interface VerseRange { book: string; from: { chapter: number; verse: number; part?: string }; to: { chapter: number; verse: number; part?: string } }
/** Découpe « Is 2, 1-5. 7; 4, 2 » en plages de versets. Renvoie `undefined` si la notation n'est pas comprise. */
export function parseRef(ref: string): VerseRange[] | undefined {
  const clean = ref.replace(/^cf\.\s*/i, '').trim();
  const whole = /^Ps (\d+)([AB]?)$/.exec(clean);
  if (whole) return [{ book: 'ps', from: { chapter: +whole[1], verse: 1 }, to: { chapter: +whole[1], verse: PSALM_END } }];
  const two = /^(.*?); ((?:[123] )?[A-Z][a-z]+ .*)$/.exec(clean);
  if (two) {
    const a = parseRef(two[1]), b = parseRef(two[2]);
    return a && b && [...a, ...b];
  }
  const m = /^((?:[123] )?[A-Z][a-z]+)\s+(.*)$/.exec(clean);
  if (!m || !BOOKS[m[1]]) return undefined;
  const book = BOOKS[m[1]], out: VerseRange[] = [];
  let chapter = 0, off = 0;
  const single = /^(abd|iudae|iud|philm|phm|2 io|3 io)$/i.test(m[1]);
  for (const chunk of m[2].split(/\s*;\s*/)) {
    let body = chunk.replace(/\bcf\.\s*/g, '').replace(/[[\]]/g, ' . ');
    const c = /^(\d+)([AB]?)\s*,\s*(.*)$/.exec(body);
    if (c) { chapter = +c[1]; off = c[1] === '18' && book === 'ps' && c[2] === 'B' ? 7 : 0; body = c[3]; }
    else if (/^\d+([AB]?)$/.test(body) && !single) return undefined;
    else if (single && !chapter) chapter = 1;
    if (off && /^(\d+)/.exec(body) && +/^(\d+)/.exec(body)![1] >= 8) off = 0;
    for (const p of body.split(/\s*(?:\.|\bet\b|\()\s*/)) {
      const s = p.replace(/\)$/, '').trim();
      if (!s) continue;
      const prev = out[out.length - 1];
      if (/^[a-z]+$/.test(s) && prev) { out.push({ book, from: { ...prev.to, part: s }, to: { ...prev.to, part: s } }); continue; }
      const nc = /^(\d+)\s*,\s*(.+)$/.exec(s);
      if (nc && !out.length) return undefined;
      const r = /^(\d+)([a-z]*)(?:\s*[–—-]+\s*(?:(\d+)\s*,\s*)?(\d+)?([a-z]*))?$/.exec(s);
      if (!r) return undefined;
      const to = r[3] ? +r[3] : chapter;
      const from = { chapter, verse: +r[1] + off, ...(r[2] && { part: r[2] }) };
      out.push({ book, from, to: r[4] ? { chapter: to, verse: +r[4] + off, ...(r[5] && { part: r[5] }) } : { ...from } });
      chapter = to;
    }
  }
  return out;
}
/** Identifiants OSIS : « gen.1.1-gen.1.5 ». */
export function toOsis(ref: string): string[] | undefined {
  return parseRef(ref)?.map(({ book: b, from: f, to: t }) => {
    const a = `${b}.${f.chapter}.${f.verse}`, z = `${b}.${t.chapter}.${t.verse}`;
    return a === z ? a : `${a}-${z}`;
  });
}
/** Numéro(s) hébreu(x) d'un psaume numéroté selon la Vulgate ou la Nova Vulgata (« 9 » → « 9-10 », « 113 » → « 114-115 »). */
export function psalmHebrew(vulgate: number): string {
  if (vulgate < 9) return `${vulgate}`;
  if (vulgate === 9) return '9-10';
  if (vulgate <= 112) return `${vulgate + 1}`;
  if (vulgate === 113) return '114-115';
  if (vulgate === 114 || vulgate === 115) return '116';
  if (vulgate <= 145) return `${vulgate + 1}`;
  if (vulgate === 146 || vulgate === 147) return '147';
  return `${vulgate}`;
}
