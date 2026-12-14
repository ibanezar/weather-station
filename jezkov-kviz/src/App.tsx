import { useCallback, useEffect, useReducer, useRef, useState } from 'react';
import { Forest } from './ui/Forest';
import { Leaves } from './ui/Leaves';
import { Pik } from './art/pik';
import { Svg } from './art/parts';
import { Art } from './art/art';
import { TileArt } from './art/tiles';
import { CATS, SUBS, catById, subById, type Cat, type Sub } from './data/categories';
import { QUESTIONS } from './data/questions';
import { load, save, today, type Saved } from './logic/store';
import { makeRound, pickRound, quizReducer, startQuiz } from './logic/round';

type Screen =
  | { n: 'start' }
  | { n: 'pick' }
  | { n: 'sub' }
  | { n: 'soon'; cat: string }
  | { n: 'quiz'; cat: string; sub?: string; key: number };

const PRAISE = ['BRAVO!', 'ODLIČNO!', 'TAKO JE!', 'SUPER!', 'ZELO DOBRO!'];

function HomeButton({ onHome }: { onHome: () => void }) {
  return (
    <button className="home" onClick={onHome} aria-label="DOMOV">
      <svg viewBox="0 0 40 40" width={38} height={38} aria-hidden="true">
        <path d="M6 20 L20 7 L34 20" fill="none" stroke="#fff" strokeWidth={4.4} strokeLinecap="round" strokeLinejoin="round" />
        <path d="M10 19 V33 H17 V24 H23 V33 H30 V19" fill="#fff" />
      </svg>
      <span>DOMOV</span>
    </button>
  );
}

function PikHero({ pose = 'greet' as 'greet' | 'think' | 'happy' }) {
  return <div className="pik-hero"><Svg vb="0 0 200 200"><Pik pose={pose} /></Svg></div>;
}

function Tile({ id, label, color, dark, size, onClick, disabled }: { id: string; label: string; color: string; dark: string; size: 'big' | 'small'; onClick: () => void; disabled?: boolean }) {
  return (
    <button className={`tile tile-${size}`} style={{ ['--c' as string]: color, ['--d' as string]: dark }} onClick={onClick} disabled={disabled} aria-label={label}>
      <span className="tile-art"><TileArt id={id} /></span>
      <span className="tile-label">{label}</span>
    </button>
  );
}

function StartScreen({ onPlay }: { onPlay: () => void }) {
  return (
    <div className="screen start">
      <div className="sign" aria-label="JEŽKOV KVIZ"><span>JEŽKOV</span><b>KVIZ</b></div>
      <div className="pik-hero big"><Svg vb="0 0 200 200"><Pik pose="greet" /></Svg></div>
      <button className="play" onClick={onPlay}>
        <svg viewBox="0 0 24 24" width={40} height={40} aria-hidden="true"><path d="M7 4 L20 12 L7 20Z" fill="#fff" stroke="#fff" strokeWidth={2.4} strokeLinejoin="round" /></svg>
        IGRAJ
      </button>
    </div>
  );
}

function PickScreen({ onPick }: { onPick: (c: Cat) => void }) {
  const big = CATS.slice(0, 2), small = CATS.slice(2);
  return (
    <div className="screen pick">
      <div className="band"><div className="band-title">IZBERI</div></div>
      <div className="pick-body">
        <div className="tiles-big">{big.map((c) => <Tile key={c.id} id={c.id} label={c.name} color={c.color} dark={c.dark} size="big" onClick={() => onPick(c)} />)}</div>
        <div className="tiles-small">{small.map((c) => <Tile key={c.id} id={c.id} label={c.name} color={c.color} dark={c.dark} size="small" onClick={() => onPick(c)} />)}</div>
      </div>
    </div>
  );
}

function SubScreen({ onSub }: { onSub: (s: Sub) => void }) {
  return (
    <div className="screen subs">
      <div className="band"><div className="band-title">ŽIVALI</div></div>
      <div className="subs-grid">
        {SUBS.map((s) => <Tile key={s.id} id={s.id} label={s.name} color={s.color} dark={s.dark} size="big" onClick={() => onSub(s)} />)}
      </div>
    </div>
  );
}

function SoonScreen({ cat }: { cat: Cat }) {
  return (
    <div className="screen soon">
      <div className="band"><div className="band-title">{cat.name}</div></div>
      <div className="soon-body">
        <PikHero pose="think" />
        <div className="soon-text">KMALU!</div>
      </div>
    </div>
  );
}

function Quiz({ cat, sub, onDone, onAgain, onHome, saved, setSaved }: { cat: Cat; sub?: Sub; onDone: () => void; onAgain: () => void; onHome: () => void; saved: Saved; setSaved: (s: Saved) => void }) {
  const [init] = useState(() => {
    const pool = QUESTIONS.filter((q) => q.kat === cat.id && (!sub || q.pod === sub.id));
    const { picked, seen } = pickRound(pool, new Set(saved.seen));
    return { round: makeRound(picked), seen };
  });
  const [state, dispatch] = useReducer(quizReducer, init.round, startQuiz);
  const [praise] = useState(() => PRAISE[Math.floor(Math.random() * PRAISE.length)]);
  const counted = useRef(false);
  // vprašanja tega kroga štejejo kot videna takoj, tudi če otrok krog prekine
  useEffect(() => { setSaved({ ...saved, seen: Array.from(init.seen) }); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, []);
  const color = sub ?? cat;

  // premik naprej po pravilnem odgovoru (en sam časovnik na vprašanje)
  useEffect(() => {
    if (state.phase !== 'right') return;
    const t = window.setTimeout(() => dispatch({ t: 'next' }), 1700);
    return () => window.clearTimeout(t);
  }, [state.phase, state.idx]);

  // zapis napredka ob koncu kroga (samo enkrat)
  useEffect(() => {
    if (state.phase !== 'done' || counted.current) return;
    counted.current = true;
    const d = today();
    setSaved({ ...saved, days: { ...saved.days, [d]: (saved.days[d] ?? 0) + 1 }, total: saved.total + 1 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.phase]);

  if (state.phase === 'done') {
    return (
      <div className="screen result">
        <div className="result-card">
          <PikHero pose="happy" />
          <div className="result-title">{praise}</div>
          <Leaves done={5} now={-1} />
          <div className="result-actions">
            <button className="play" onClick={onDone}>NAPREJ</button>
            <button className="play alt" onClick={onAgain}>ŠE ENKRAT</button>
          </div>
        </div>
        <HomeButton onHome={onHome} />
      </div>
    );
  }

  const cur = state.round[state.idx];
  const { q, order } = cur;
  const right = state.phase === 'right';
  const hint = state.mistakes >= 2 && !right;
  return (
    <div className={`screen quiz ${right ? 'is-right' : ''}`} style={{ ['--c' as string]: color.color, ['--tint' as string]: color.tint }}>
      <div className="band">
        <Leaves done={state.idx + (right ? 1 : 0)} now={right ? -1 : state.idx} />
      </div>
      <div className="quiz-body">
        <div className="stage" key={q.id}>
          <div className="picture"><Art id={q.qp} /></div>
          <h1 className="question">{q.q}</h1>
          <div className="fb" aria-live="polite">
            {right && <><div className="pill ok">{praise}</div><div className="fb-pik"><Svg vb="0 0 200 200"><Pik pose="happy" /></Svg></div></>}
            {!right && state.mistakes > 0 && <><div className="pill retry" key={state.mistakes}>POSKUSI ŠE ENKRAT</div><div className="fb-pik"><Svg vb="0 0 200 200"><Pik pose="think" /></Svg></div></>}
          </div>
        </div>
        <div className="answers" key={`a-${q.id}`}>
          {order.map((ai, slot) => {
            const isRight = ai === 0;
            const wrong = state.wrong.includes(slot);
            const cls = ['ans', wrong ? 'wrong' : '', right && isRight ? 'right' : '', right && !isRight ? 'dim' : '', hint && isRight ? 'hint' : ''].join(' ');
            return (
              <button key={slot} className={cls} onClick={() => dispatch({ t: 'answer', slot })} disabled={wrong} aria-label={q.a[ai]}>
                <span className="thumb"><Art id={q.ap[ai]} /></span>
                <span className="ans-text">{q.a[ai]}</span>
                {right && isRight && <svg className="tick" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#4F9D69" /><path d="M6.5 12.5 L10.5 16.5 L17.5 8" fill="none" stroke="#fff" strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round" /></svg>}
              </button>
            );
          })}
        </div>
      </div>
      <HomeButton onHome={onHome} />
    </div>
  );
}

export default function App() {
  const [screen, setScreen] = useState<Screen>({ n: 'start' });
  const [saved, setSavedState] = useState<Saved>(() => load());
  const setSaved = useCallback((s: Saved) => { setSavedState(s); save(s); }, []);
  const go = useCallback((s: Screen) => setScreen((cur) => (JSON.stringify(cur) === JSON.stringify(s) ? cur : s)), []);
  const home = useCallback(() => setScreen({ n: 'start' }), []);

  useEffect(() => { document.documentElement.dataset.calm = saved.settings.calm ? '1' : '0'; }, [saved.settings.calm]);

  let body;
  if (screen.n === 'start') body = <StartScreen onPlay={() => go({ n: 'pick' })} />;
  else if (screen.n === 'pick') body = <PickScreen onPick={(c) => (c.sub ? go({ n: 'sub' }) : c.ready ? go({ n: 'quiz', cat: c.id, key: Date.now() }) : go({ n: 'soon', cat: c.id }))} />;
  else if (screen.n === 'sub') body = <SubScreen onSub={(s) => go({ n: 'quiz', cat: 'zivali', sub: s.id, key: Date.now() })} />;
  else if (screen.n === 'soon') body = <SoonScreen cat={catById(screen.cat)} />;
  else body = (
    <Quiz key={screen.key} cat={catById(screen.cat)} sub={screen.sub ? subById(screen.sub) : undefined} saved={saved} setSaved={setSaved}
      onDone={() => go({ n: 'pick' })} onAgain={() => setScreen({ n: 'quiz', cat: screen.cat, sub: screen.sub, key: Date.now() })} onHome={home} />
  );

  return (
    <div className="app">
      <Forest />
      {body}
      {screen.n !== 'start' && screen.n !== 'quiz' && <HomeButton onHome={home} />}
    </div>
  );
}
