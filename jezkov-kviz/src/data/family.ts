/** Imena družine (samo za prikaz v aplikaciji; nič se ne pošilja nikamor). */
export const FAMILY = { child: 'IZAK', sister: 'EMA', dad: 'FILIP', mom: 'MOJCA' } as const;

/** Fotografije družine so v git shranjene samo šifrirane (`public/druzina.enc`, geslo ni v repozitoriju);
 *  izvirniki so v `private/druzina/` (izven gita). Brez odklepa se pokaže barvni krog z začetnico. */
export const PEOPLE = {
  mojca: { name: 'MOJCA', letter: 'M', color: '#3FA7A0', tint: '#D8F0EE' },
  ema: { name: 'EMA', letter: 'E', color: '#9B7EDE', tint: '#EBE3FA' },
  filip: { name: 'FILIP', letter: 'F', color: '#5BA8D9', tint: '#DDEEF8' },
  izak: { name: 'IZAK', letter: 'I', color: '#F29E4C', tint: '#FDEBD3' },
} as const;
export type Who = keyof typeof PEOPLE;
export const isWho = (s: string): s is Who => s in PEOPLE;
