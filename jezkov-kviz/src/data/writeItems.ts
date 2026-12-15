/** Postavke za pisanje: črke, števke in imena (vsaka postavka je zaporedje črk ali števk, ki jih otrok piše ena za drugo). */
export type WTab = 'c' | 's' | 'i';
export interface WItem { key: string; tab: WTab; label: string; letters: string[]; art?: string; say: string }
export const WTABS: { id: WTab; name: string }[] = [{ id: 'c', name: 'ČRKE' }, { id: 's', name: 'ŠTEVILA' }, { id: 'i', name: 'IMENA' }];

/** Beseda in sličica ob vsaki črki (sličice, ki že obstajajo v aplikaciji). */
const LETTER_WORD: Record<string, [string, string]> = {
  A: ['AVTO', 't:avto'], B: ['BANANA', 't:banana'], C: ['CVET', 't:cvet'], Č: ['ČEBELA', 'cebela'], D: ['DREVO', 't:drevo'], E: ['EMA', 'p:ema'],
  F: ['FILIP', 'p:filip'], G: ['GOS', 'gos'], H: ['HIŠA', 't:hisica'], I: ['IZAK', 'p:izak'], J: ['JEŽ', 'jez'], K: ['KRAVA', 'krava'], L: ['LEV', 'lev'],
  M: ['MIŠ', 'mis'], N: ['NOS', 't:nos'], O: ['OPICA', 'opica'], P: ['PES', 'pes'], R: ['RIBA', 'riba'], S: ['SONCE', 't:sonce'], Š: ['ŠKOLJKA', 'skoljka'],
  T: ['TIGER', 'tiger'], U: ['UHO', 't:uho'], V: ['VLAK', 't:vlak'], Z: ['ZOB', 't:zob'], Ž: ['ŽABA', 'zaba'],
};
export const ABC = 'ABCČDEFGHIJKLMNOPRSŠTUVZŽ'.split('');

export const WITEMS: WItem[] = [
  ...ABC.map((ch): WItem => ({ key: `c:${ch}`, tab: 'c', label: ch, letters: [ch], art: LETTER_WORD[ch][1], say: `${ch} KOT ${LETTER_WORD[ch][0]}` })),
  ...'1234567890'.split('').map((d): WItem => ({ key: `s:${d}`, tab: 's', label: d, letters: [d], art: d === '0' ? undefined : `n:${d}`, say: `ŠTEVILKA ${d}` })),
  { key: 'i:IZAK', tab: 'i', label: 'IZAK', letters: ['I', 'Z', 'A', 'K'], art: 'p:izak', say: 'IZAK' },
  { key: 'i:EMA', tab: 'i', label: 'EMA', letters: ['E', 'M', 'A'], art: 'p:ema', say: 'EMA' },
  { key: 'i:MOJCA', tab: 'i', label: 'MOJCA', letters: ['M', 'O', 'J', 'C', 'A'], art: 'p:mojca', say: 'MOJCA' },
  { key: 'i:FILIP', tab: 'i', label: 'FILIP', letters: ['F', 'I', 'L', 'I', 'P'], art: 'p:filip', say: 'FILIP' },
  { key: 'i:MAMA', tab: 'i', label: 'MAMA', letters: ['M', 'A', 'M', 'A'], art: 'p:mojca', say: 'MAMA' },
  { key: 'i:OČE', tab: 'i', label: 'OČE', letters: ['O', 'Č', 'E'], art: 'p:filip', say: 'OČE' },
];
export const itemsOf = (tab: WTab) => WITEMS.filter((i) => i.tab === tab);
