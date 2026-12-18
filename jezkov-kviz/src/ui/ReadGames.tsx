import { useEffect, useRef, useState } from 'react';
import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { Art } from '../art/art';
import { Leaves } from './Leaves';
import { HomeButton, PikHero } from './common';
import { FAMILY } from '../data/family';
import { today, type Saved } from '../logic/store';
import type { Level } from '../data/questions';

/** Dve igri za BRANJE: sestavljanje besede iz črk in spomin (beseda + sličica). Brez zvoka, samo VELIKE TISKANE ČRKE. */

/** (beseda, koda sličice). Besede so izbrane tako, da je sličica nedvoumna. */
const WORDS: [string, string][] = [
  ['PES', 'pes'], ['LEV', 'lev'], ['RAK', 'rak'], ['MIŠ', 'mis'], ['JEŽ', 'jez'], ['ZOB', 't:zob'], ['NOS', 't:nos'], ['SLON', 'slon'], ['LIST', 't:list'],
  ['VLAK', 't:vlak'], ['STOL', 't:stol'], ['CVET', 't:cvet'], ['SNEG', 't:sneg'], ['UHO', 't:uho'], ['OČI', 't:oci'],
  ['RIBA', 'riba'], ['OVCA', 'ovca'], ['RACA', 'raca'], ['SOVA', 'sova'], ['ŽABA', 'zaba'], ['KAČA', 'kaca'], ['KOZA', 'koza'], ['MUHA', 'muha'],
  ['ŽOGA', 't:zoga'], ['HIŠA', 't:hisica'], ['LUNA', 't:luna'], ['KAPA', 't:kapa'], ['VODA', 't:voda'], ['ROKA', 't:roka'], ['AVTO', 't:avto'], ['KOLO', 't:kolo'],
  ['KRAVA', 'krava'], ['PANDA', 'panda'], ['ZAJEC', 'zajec'], ['MAČKA', 'macka'], ['PAJEK', 'pajek'], ['ŽELVA', 'zelva'], ['SONCE', 't:sonce'],
  ['DREVO', 't:drevo'], ['MLEKO', 't:mleko'], ['JAJCA', 't:jajca'], ['OBLAK', 't:oblak'], ['KOKOŠ', 'kokos'],
  ['ZVEZDA', 't:zvezda'], ['LADJA', 't:ladja'], ['ČEBELA', 'cebela'], ['OPICA', 'opica'], ['MEDVED', 'medved'], ['LISICA', 'lisica'], ['BANANA', 't:banana'],
];
const LETTERS = Array.from('ABCČDEFGHIJKLMNOPRSŠTUVZŽ');
export const PRAISE = ['BRAVO!', 'ODLIČNO!', 'TAKO JE!', 'SUPER!', 'ZELO DOBRO!', `BRAVO, ${FAMILY.child}!`, `SUPER, ${FAMILY.child}!`];

export function shuffle<T>(a: T[]): T[] {
  const r = a.slice();
  for (let i = r.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [r[i], r[j]] = [r[j], r[i]]; }
  return r;
}

/** Besede, ki jih igra uporabi na posamezni stopnji (dolžina besede). */
export function wordsFor(level: Level): [string, string][] {
  const len = (w: string) => Array.from(w).length;
  if (level === 1) return WORDS.filter(([w]) => len(w) <= 4);
  if (level === 2) return WORDS.filter(([w]) => len(w) >= 4 && len(w) <= 5);
  return WORDS.filter(([w]) => len(w) === 5);
}

/** Črke za sestavljanje: pri LAHKO samo črke besede, pri SREDNJE pomešane, pri TEŽKO še ena odvečna (največ 6 ploščic: dve vrsti po tri). */
export function tilesFor(word: string, level: Level): string[] {
  const chars = Array.from(word);
  let tiles = chars.slice();
  if (level === 3) {
    const extra = shuffle(LETTERS.filter((c) => !chars.includes(c))).slice(0, 1);
    tiles = tiles.concat(extra);
  }
  let t = shuffle(tiles);
  for (let i = 0; i < 8 && level > 1 && t.slice(0, chars.length).join('') === word; i++) t = shuffle(tiles);
  return t;
}

export function Done({ onDone, onHome, praise }: { onDone: () => void; onHome: () => void; praise: string }) {
  return (
    <div className="screen result">
      <div className="result-card">
        <PikHero pose="happy" />
        <div className="result-title">{praise}</div>
        <Leaves done={5} now={-1} />
        <div className="result-actions"><button className="play" onClick={onDone}>NAPREJ</button></div>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}

/** Ob koncu igre se krog šteje enkrat (kot pri kvizu). */
export function useCountRound(done: boolean, saved: Saved, setSaved: (s: Saved) => void) {
  const counted = useRef(false);
  useEffect(() => {
    if (!done || counted.current) return;
    counted.current = true;
    const d = today();
    setSaved({ ...saved, days: { ...saved.days, [d]: (saved.days[d] ?? 0) + 1 }, total: saved.total + 1 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [done]);
}

export interface Props { saved: Saved; setSaved: (s: Saved) => void; onDone: () => void; onHome: () => void }

/* ------------------------------------------------------------------ SESTAVI BESEDO */

interface SRound { word: string; art: string; tiles: string[] }
function makeSestavi(level: Level): SRound[] {
  const pool = shuffle(wordsFor(level)).slice(0, 5);
  return pool.map(([word, art]) => ({ word, art, tiles: tilesFor(word, level) }));
}

export function SestaviGame({ saved, setSaved, onDone, onHome }: Props) {
  const level = saved.level;
  const [round] = useState(() => makeSestavi(level));
  const [idx, setIdx] = useState(0);
  const [filled, setFilled] = useState(0);
  const [used, setUsed] = useState<number[]>([]);
  const [bad, setBad] = useState<{ i: number; n: number } | null>(null);
  const [mistakes, setMistakes] = useState(0);
  const [phase, setPhase] = useState<'play' | 'right' | 'done'>('play');
  const [praise] = useState(() => PRAISE[Math.floor(Math.random() * PRAISE.length)]);
  useCountRound(phase === 'done', saved, setSaved);

  useEffect(() => {
    if (phase !== 'right') return;
    const t = window.setTimeout(() => {
      if (idx >= round.length - 1) { setPhase('done'); return; }
      setIdx(idx + 1); setFilled(0); setUsed([]); setMistakes(0); setBad(null); setPhase('play');
    }, 1500);
    return () => window.clearTimeout(t);
  }, [phase, idx, round.length]);

  if (phase === 'done') return <Done onDone={onDone} onHome={onHome} praise={praise} />;

  const cur = round[idx];
  const chars = Array.from(cur.word);
  const right = phase === 'right';
  const tap = (i: number) => {
    if (right || used.includes(i)) return;
    if (cur.tiles[i] === chars[filled]) {
      const nf = filled + 1;
      setUsed([...used, i]); setFilled(nf); setBad(null);
      if (nf === chars.length) setPhase('right');
    } else {
      setMistakes(mistakes + 1); setBad({ i, n: mistakes + 1 });
    }
  };
  return (
    <div className={`screen rg rg-sestavi ${right ? 'is-right' : ''}`} style={{ ['--c' as string]: '#4F9D69', ['--tint' as string]: '#E1F2E5' }}>
      <div className="band"><Leaves done={idx + (right ? 1 : 0)} now={right ? -1 : idx} /></div>
      <div className="rg-body">
        <div className="rg-top">
          <div className="rg-pic" key={cur.word}><Art id={cur.art} /></div>
          <div className="rg-slots" role="img" aria-label={`${cur.word}: ${filled} / ${chars.length}`}>
            {chars.map((c, i) => (
              <span key={i} className={`rg-slot ${i < filled ? 'on' : ''} ${i === filled && !right ? 'next' : ''}`}>
                {i < filled ? c : level === 1 ? <span className="ghost">{c}</span> : ''}
              </span>
            ))}
          </div>
          {right && <div className="rg-ok"><div className="pill ok">{praise}</div><div className="fb-pik"><Svg vb="0 0 200 200"><Pik pose="happy" /></Svg></div></div>}
        </div>
        <div className="rg-tiles" key={`t-${idx}`}>
          {cur.tiles.map((c, i) => {
            const isUsed = used.includes(i);
            const hint = mistakes >= 2 && !isUsed && c === chars[filled] && !right;
            return (
              <button key={i} className={`rg-tile ${isUsed ? 'used' : ''} ${bad && bad.i === i ? 'wrong' : ''} ${hint ? 'hint' : ''}`}
                onClick={() => tap(i)} disabled={isUsed} aria-label={c} data-n={bad && bad.i === i ? bad.n : 0}>{c}</button>
            );
          })}
        </div>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}

/* ------------------------------------------------------------------ SPOMIN */

interface Card { id: number; pair: number; kind: 'pic' | 'word'; word: string; art: string }
const PAIRS: Record<Level, number> = { 1: 3, 2: 4, 3: 6 };
function makeSpomin(level: Level): Card[] {
  const pool = shuffle(WORDS.filter(([w]) => Array.from(w).length <= 5)).slice(0, PAIRS[level]);
  const cards: Card[] = [];
  pool.forEach(([word, art], pair) => {
    cards.push({ id: pair * 2, pair, kind: 'pic', word, art });
    cards.push({ id: pair * 2 + 1, pair, kind: 'word', word, art });
  });
  return shuffle(cards);
}

export function SpominGame({ saved, setSaved, onDone, onHome }: Props) {
  const level = saved.level;
  const [cards] = useState(() => makeSpomin(level));
  const [open, setOpen] = useState<number[]>([]);       // indeksi odprtih kartic (največ 2)
  const [matched, setMatched] = useState<number[]>([]);  // pari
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
    }, same ? 700 : 1300);
    return () => window.clearTimeout(t);
  }, [open, cards]);

  useEffect(() => {
    if (phase !== 'play' || matched.length < PAIRS[level]) return;
    const t = window.setTimeout(() => setPhase('done'), 900);
    return () => window.clearTimeout(t);
  }, [matched, level, phase]);

  if (phase === 'done') return <Done onDone={onDone} onHome={onHome} praise={praise} />;

  const n = PAIRS[level];
  const tap = (i: number) => {
    if (lock || open.includes(i) || matched.includes(cards[i].pair)) return;
    setOpen([...open, i]);
  };
  return (
    <div className="screen rg rg-spomin" style={{ ['--c' as string]: '#E8776F', ['--tint' as string]: '#FBE3E0' }}>
      <div className="band"><Leaves done={matched.length} now={-1} total={n} /></div>
      <div className="rg-body">
        <div className="rg-grid" data-n={n}>
          {cards.map((c, i) => {
            const isMatched = matched.includes(c.pair);
            const face = open.includes(i) || isMatched;
            return (
              <button key={c.id} className={`rg-card ${face ? 'face' : 'back'} ${isMatched ? 'matched' : ''} ${c.kind}`} onClick={() => tap(i)}
                aria-label={face ? c.word : 'KARTICA'} disabled={isMatched}>
                {face ? (c.kind === 'pic' ? <span className="rg-card-art"><Art id={c.art} /></span> : <span className="rg-card-word" data-len={Array.from(c.word).length}>{c.word}</span>)
                  : <span className="rg-card-back" aria-hidden="true"><svg viewBox="0 0 44 52"><path d="M22 3 C 40 15 44 37 22 49 C 0 37 4 15 22 3Z" fill="#4F9D69" /><path d="M22 12 V 46" stroke="#35764D" strokeWidth={3} strokeLinecap="round" /></svg></span>}
              </button>
            );
          })}
        </div>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}
