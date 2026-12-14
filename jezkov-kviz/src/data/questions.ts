import raw from './vprasanja.json';

/** Prvi odgovor v datoteki je pravilen; aplikacija vrstni red vedno premeša. */
export interface Question { id: string; kat: string; pod?: string; q: string; a: string[]; qp: string; ap: string[] }
export const QUESTIONS = raw as Question[];
