/** Kategorije in podkategorije. Vsa besedila so VELIKE TISKANE ČRKE. */
export interface Sub { id: string; name: string; color: string; dark: string; tint: string }
export interface Cat { id: string; name: string; color: string; dark: string; tint: string; sub?: Sub[]; ready: boolean }

export const SUBS: Sub[] = [
  { id: 'domace', name: 'DOMAČE', color: '#F29E4C', dark: '#C97A2C', tint: '#FDEBD3' },
  { id: 'gozd', name: 'GOZD IN TRAVNIK', color: '#4F9D69', dark: '#35764D', tint: '#E1F2E5' },
  { id: 'divje', name: 'DIVJE ŽIVALI SVETA', color: '#E9B422', dark: '#B98A0C', tint: '#FCF1CB' },
  { id: 'morje', name: 'MORJE IN LED', color: '#5BA8D9', dark: '#3A83B3', tint: '#DDEEF8' },
  { id: 'znalci', name: 'ZA POZNAVALCE', color: '#9B7EDE', dark: '#7658BC', tint: '#EBE3FA' },
  { id: 'vse', name: 'VSE ŽIVALI', color: '#E8776F', dark: '#BF524A', tint: '#FBE3E0' },
];

/** Podkategorija »vse« meša vprašanja vseh štirih skupin. */
export const MIX_SUB = 'vse';

export const CATS: Cat[] = [
  { id: 'zivali', name: 'ŽIVALI', color: '#4F9D69', dark: '#35764D', tint: '#E1F2E5', sub: SUBS, ready: true },
  { id: 'junaki', name: 'JUNAKI', color: '#5BA8D9', dark: '#3A83B3', tint: '#DDEEF8', ready: true },
  { id: 'branje', name: 'BRANJE', color: '#8DB63C', dark: '#668C1F', tint: '#EBF3D2', ready: true },
  { id: 'narava', name: 'NARAVA', color: '#3FA7A0', dark: '#2B807A', tint: '#D8F0EE', ready: true },
  { id: 'stevila', name: 'ŠTEVILA', color: '#F29E4C', dark: '#C97A2C', tint: '#FDEBD3', ready: true },
  { id: 'barve', name: 'BARVE IN OBLIKE', color: '#9B7EDE', dark: '#7658BC', tint: '#EBE3FA', ready: true },
  { id: 'telo', name: 'TELO IN ZDRAVJE', color: '#E8776F', dark: '#BF524A', tint: '#FBE3E0', ready: true },
  { id: 'anglescina', name: 'ANGLEŠČINA', color: '#E0689A', dark: '#B8416F', tint: '#FBE1EC', ready: true },
  { id: 'promet', name: 'PROMET IN VARNOST', color: '#E9B422', dark: '#B98A0C', tint: '#FCF1CB', ready: true },
];

export const catById = (id: string) => CATS.find((c) => c.id === id)!;
export const subById = (id: string) => SUBS.find((s) => s.id === id)!;
