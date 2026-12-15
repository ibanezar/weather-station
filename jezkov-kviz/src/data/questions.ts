import raw from './vprasanja.json';

/** Prvi odgovor v datoteki je pravilen; aplikacija vrstni red vedno premeša. */
export type Level = 1 | 2 | 3;
/** `lvl`: težavnost vprašanja (1 LAHKO, 2 SREDNJE, 3 TEŽKO). */
export interface Question { id: string; kat: string; pod?: string; q: string; a: string[]; qp: string; ap: string[]; lvl: Level }
export const QUESTIONS = raw as Question[];
