import type { Level, Question } from '../data/questions';

export const ROUND_LEN = 5;

export function shuffle<T>(a: readonly T[], rnd: () => number = Math.random): T[] {
  const r = a.slice();
  for (let i = r.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [r[i], r[j]] = [r[j], r[i]];
  }
  return r;
}

/** V krogu se vprašanja ne ponavljajo; najprej pridejo na vrsto še nevidena. */
export function pickRound(pool: Question[], seen: ReadonlySet<string>, rnd: () => number = Math.random): { picked: Question[]; seen: Set<string> } {
  const next = new Set(seen);
  let unseen = pool.filter((q) => !next.has(q.id));
  if (unseen.length < ROUND_LEN) {
    // vsa (ali skoraj vsa) videna: začnemo znova, ostalo iz že videnih
    const rest = shuffle(pool.filter((q) => next.has(q.id)), rnd);
    pool.forEach((q) => next.delete(q.id));
    unseen = [...unseen, ...rest.slice(0, ROUND_LEN - unseen.length)];
    const picked = shuffle(unseen, rnd).slice(0, ROUND_LEN);
    picked.forEach((q) => next.add(q.id));
    return { picked, seen: next };
  }
  const picked = shuffle(unseen, rnd).slice(0, ROUND_LEN);
  picked.forEach((q) => next.add(q.id));
  return { picked, seen: next };
}

export interface RoundQ { q: Question; order: number[] }

/** order[i] = indeks odgovora (0 = pravilen), ki je prikazan na mestu i. */
export const makeRound = (picked: Question[], rnd: () => number = Math.random): RoundQ[] =>
  picked.map((q) => ({ q, order: shuffle(q.a.map((_, i) => i), rnd) }));

export interface QuizState {
  round: RoundQ[]; idx: number; phase: 'ask' | 'right' | 'done'; wrong: number[]; mistakes: number; firstTry: boolean[];
}
export type QuizAction = { t: 'answer'; slot: number } | { t: 'next' };

export const startQuiz = (round: RoundQ[]): QuizState => ({ round, idx: 0, phase: 'ask', wrong: [], mistakes: 0, firstTry: [] });

/** Čist reducer: večkratno hitro tapkanje ne more pokvariti stanja. */
export function quizReducer(s: QuizState, a: QuizAction): QuizState {
  if (a.t === 'answer') {
    if (s.phase !== 'ask' || s.wrong.includes(a.slot)) return s;
    const cur = s.round[s.idx];
    if (!cur || a.slot < 0 || a.slot >= cur.order.length) return s;
    if (cur.order[a.slot] === 0) return { ...s, phase: 'right', firstTry: [...s.firstTry, s.mistakes === 0] };
    return { ...s, wrong: [...s.wrong, a.slot], mistakes: s.mistakes + 1 };
  }
  if (s.phase !== 'right') return s;
  if (s.idx + 1 >= s.round.length) return { ...s, phase: 'done' };
  return { ...s, idx: s.idx + 1, phase: 'ask', wrong: [], mistakes: 0 };
}

/** Krog glede na težavnost: najprej vprašanja izbrane stopnje, nato sosednja (po potrebi še dlje, da je dovolj vprašanj).
 *  Nevidena vprašanja imajo prednost; ko je vseh blizu videnih, se videna blizu začnejo znova. */
export function pickRoundLevel(pool: Question[], seen: ReadonlySet<string>, level: Level, rnd: () => number = Math.random): { picked: Question[]; seen: Set<string> } {
  const dist = (q: Question) => Math.abs(q.lvl - level);
  const near1 = pool.filter((q) => dist(q) <= 1).length;
  const reach = near1 >= 10 ? 1 : 2;
  const near = pool.filter((q) => dist(q) <= reach);
  const next = new Set(seen);
  let unseen = near.filter((q) => !next.has(q.id));
  if (unseen.length < ROUND_LEN) {
    const rest = shuffle(near.filter((q) => next.has(q.id)), rnd);
    near.forEach((q) => next.delete(q.id));
    unseen = [...unseen, ...rest.slice(0, ROUND_LEN - unseen.length)];
  }
  // znotraj nevidenih: bližje stopnji najprej, med enako blizu naključno
  const ordered = shuffle(unseen, rnd).sort((a, b) => dist(a) - dist(b));
  const picked = shuffle(ordered.slice(0, ROUND_LEN), rnd);
  picked.forEach((q) => next.add(q.id));
  return { picked, seen: next };
}
