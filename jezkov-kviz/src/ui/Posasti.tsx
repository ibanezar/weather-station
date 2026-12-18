import { useEffect, useState } from 'react';
import { Art } from '../art/art';
import { MONSTER_IDS } from '../art/posasti';
import { Leaves } from './Leaves';
import { HomeButton } from './common';
import { Done, PRAISE, shuffle, useCountRound, type Props } from './ReadGames';
import type { Level } from '../data/questions';

/** SPOMIN S POŠASTMI: poišči dve enaki pošasti. Brez zvoka, brez besedila na karticah. */

export interface PCard { id: number; pair: number; monster: string }

/** Število parov po težavnosti: LAHKO 3, SREDNJE 4, TEŽKO 6. */
export const POSASTI_PAIRS: Record<Level, number> = { 1: 3, 2: 4, 3: 6 };

/** Pomešane kartice: vsaka izbrana pošast dvakrat, pari so različne pošasti. */
export function makePosasti(level: Level, pick: (a: string[]) => string[] = shuffle): PCard[] {
  const monsters = pick(MONSTER_IDS.slice()).slice(0, POSASTI_PAIRS[level]);
  const cards: PCard[] = [];
  monsters.forEach((monster, pair) => {
    cards.push({ id: pair * 2, pair, monster });
    cards.push({ id: pair * 2 + 1, pair, monster });
  });
  return shuffle(cards);
}

export function PosastiGame({ saved, setSaved, onDone, onHome }: Props) {
  const level = saved.level;
  const [cards] = useState(() => makePosasti(level));
  const [open, setOpen] = useState<number[]>([]);       // indeksi odprtih kartic (največ 2)
  const [matched, setMatched] = useState<number[]>([]);  // najdeni pari
  const [lock, setLock] = useState(false);
  const [phase, setPhase] = useState<'play' | 'done'>('play');
  const [praise] = useState(() => PRAISE[Math.floor(Math.random() * PRAISE.length)]);
  useCountRound(phase === 'done', saved, setSaved);

  // dve odprti kartici: par ostane odprt, drugače se po kratkem času obrneta nazaj
  useEffect(() => {
    if (open.length !== 2) return;
    const [a, b] = open;
    const same = cards[a].pair === cards[b].pair;
    setLock(true);
    const t = window.setTimeout(() => {
      if (same) setMatched((m) => [...m, cards[a].pair]);
      setOpen([]); setLock(false);
    }, same ? 800 : 1300);
    return () => window.clearTimeout(t);
  }, [open, cards]);

  useEffect(() => {
    if (phase !== 'play' || matched.length < POSASTI_PAIRS[level]) return;
    const t = window.setTimeout(() => setPhase('done'), 900);
    return () => window.clearTimeout(t);
  }, [matched, level, phase]);

  if (phase === 'done') return <Done onDone={onDone} onHome={onHome} praise={praise} />;

  const n = POSASTI_PAIRS[level];
  const tap = (i: number) => {
    if (lock || open.includes(i) || matched.includes(cards[i].pair)) return;
    setOpen([...open, i]);
  };
  return (
    <div className="screen rg rg-spomin rg-posasti" style={{ ['--c' as string]: '#6F63D8', ['--tint' as string]: '#E4E1F8' }}>
      <div className="band"><Leaves done={matched.length} now={-1} total={n} /></div>
      <div className="rg-body">
        <div className="rg-grid" data-n={n}>
          {cards.map((c, i) => {
            const isMatched = matched.includes(c.pair);
            const face = open.includes(i) || isMatched;
            return (
              <button key={c.id} className={`rg-card ${face ? 'face' : 'back'} ${isMatched ? 'matched' : ''}`} onClick={() => tap(i)}
                aria-label={face ? 'POŠAST' : 'KARTICA'} disabled={isMatched} data-m={face ? c.monster : undefined}>
                {face
                  ? <span className="rg-card-art"><Art id={`m:${c.monster}`} /></span>
                  : (
                    <span className="rg-card-back" aria-hidden="true">
                      <svg viewBox="0 0 64 64">
                        <path d="M10 36 Q32 56 54 36" fill="none" stroke="#6F63D8" strokeWidth={5.5} strokeLinecap="round" />
                        <path d="M18 44 l-5 6 M32 49 v8 M46 44 l5 6" fill="none" stroke="#6F63D8" strokeWidth={4.5} strokeLinecap="round" />
                        <path d="M46 10 l2.4 5.4 5.8 .7 -4.3 4 1.2 5.8 -5.1 -2.9 -5.1 2.9 1.2 -5.8 -4.3 -4 5.8 -.7Z" fill="#FFD166" />
                      </svg>
                    </span>
                  )}
              </button>
            );
          })}
        </div>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}
