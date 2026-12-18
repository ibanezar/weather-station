import { useCallback, useEffect, useReducer, useRef, useState } from 'react';
import { Forest } from './ui/Forest';
import { TimeBar, TimeUp, usePlayTimer } from './ui/TimeBar';
import { Leaves } from './ui/Leaves';
import { Pik } from './art/pik';
import { HomeButton, LevelButton, PikHero } from './ui/common';
import { Svg } from './art/parts';
import { Art } from './art/art';
import { TileArt } from './art/tiles';
import { CATS, GAME_TILES, catById, subById, type Cat, type GameTile, type Sub } from './data/categories';
import { QUESTIONS } from './data/questions';
import { FAMILY } from './data/family';
import { load, save, today, type Saved } from './logic/store';
import { BreakScreen, HoldButton, MyForestScreen, ParentScreen, RewardScreen, SleepScreen } from './ui/Screens3';
import { DrawScreen, GalleryScreen } from './ui/Draw';
import { TraceScreen, WritePick } from './ui/Write';
import type { WTab } from './data/writeItems';
import { makeRound, pickRoundLevel, quizReducer, startQuiz } from './logic/round';
import { SestaviGame, SpominGame } from './ui/ReadGames';
import { PosastiGame } from './ui/Posasti';

type Screen =
  | { n: 'start' }
  | { n: 'pick' }
  | { n: 'sub'; cat: string }
  | { n: 'game'; kind: 'sestavi' | 'spomin' | 'posasti'; key: number }
  | { n: 'soon'; cat: string }
  | { n: 'quiz'; cat: string; sub?: string; key: number }
  | { n: 'draw'; id?: string; key: number } | { n: 'gallery' }
  | { n: 'write' } | { n: 'trace'; tab: WTab; idx: number; key: number }
  | { n: 'reward' } | { n: 'break' } | { n: 'sleep' } | { n: 'forest' } | { n: 'parent' };

const PRAISE = ['BRAVO!', 'ODLIČNO!', 'TAKO JE!', 'SUPER!', 'ZELO DOBRO!', `BRAVO, ${FAMILY.child}!`, `SUPER, ${FAMILY.child}!`];

function Tile({ id, label, color, dark, size, onClick, disabled }: { id: string; label: string; color: string; dark: string; size: 'big' | 'small'; onClick: () => void; disabled?: boolean }) {
  return (
    <button className={`tile tile-${size}`} style={{ ['--c' as string]: color, ['--d' as string]: dark }} onClick={onClick} disabled={disabled} aria-label={label}>
      <span className="tile-art"><TileArt id={id} /></span>
      <span className="tile-label">{label}</span>
    </button>
  );
}

function StartScreen({ onPlay, onDraw, onWrite, onForest, onParent }: { onPlay: () => void; onDraw: () => void; onWrite: () => void; onForest: () => void; onParent: () => void }) {
  return (
    <div className="screen start">
      <button className="forest-btn" onClick={onForest} aria-label="MOJ GOZD">
        <svg viewBox="0 0 40 40" width={36} height={36} aria-hidden="true">
          <path d="M20 4 L31 20 H9Z" fill="#fff" /><path d="M20 12 L33 30 H7Z" fill="#fff" /><rect x="17" y="30" width="6" height="7" rx="2" fill="#fff" />
        </svg>
        <span>MOJ GOZD</span>
      </button>
      <HoldButton onHold={onParent} />
      <div className="hello"><span className="hello-face"><Art id="p:izak" /></span>ZDRAVO, {FAMILY.child}!</div>
      <div className="sign" aria-label="JEŽKOV KVIZ"><span>JEŽKOV</span><b>KVIZ</b></div>
      <div className="pik-hero big"><Svg vb="0 0 200 200"><Pik pose="greet" /></Svg></div>
      <div className="start-actions">
        <button className="play" onClick={onPlay}>
          <svg viewBox="0 0 24 24" width={40} height={40} aria-hidden="true"><path d="M7 4 L20 12 L7 20Z" fill="#fff" stroke="#fff" strokeWidth={2.4} strokeLinejoin="round" /></svg>
          IGRAJ
        </button>
        <div className="start-row">
          <button className="play alt draw-btn" onClick={onDraw}>
            <svg viewBox="0 0 40 40" width={40} height={40} aria-hidden="true"><path d="M8 32 L10 24 L26 8 Q29 5 32 8 Q35 11 32 14 L16 30Z" fill="#fff" /><path d="M8 32 L10 24 L16 30Z" fill="#FFD166" /><path d="M24 10 L30 16" stroke="#F29E4C" strokeWidth={3} /></svg>
            RISAJ
          </button>
          <button className="play write-btn" onClick={onWrite}>
            <svg viewBox="0 0 40 40" width={40} height={40} aria-hidden="true"><path d="M7 34 L20 5 L33 34 M12 25 H28" fill="none" stroke="#fff" strokeWidth={5.4} strokeLinecap="round" strokeLinejoin="round" /></svg>
            PIŠI
          </button>
        </div>
      </div>
    </div>
  );
}

function PickScreen({ onPick, onGame, saved, setSaved }: { onPick: (c: Cat) => void; onGame: (g: GameTile) => void; saved: Saved; setSaved: (s: Saved) => void }) {
  const big = CATS.slice(0, 3), small = CATS.slice(3);
  return (
    <div className="screen pick">
      <div className="band"><div className="band-title">IZBERI</div></div>
      <div className="pick-body">
        <div className="tiles-big">{big.map((c) => <Tile key={c.id} id={c.id} label={c.name} color={c.color} dark={c.dark} size="big" onClick={() => onPick(c)} />)}</div>
        <div className="tiles-small">{small.map((c) => <Tile key={c.id} id={c.id} label={c.name} color={c.color} dark={c.dark} size="small" onClick={() => onPick(c)} />)}</div>
        <div className="tiles-game">
          {GAME_TILES.map((g) => (
            <button key={g.id} className="tile tile-wide" style={{ ['--c' as string]: g.color, ['--d' as string]: g.dark }} onClick={() => onGame(g)} aria-label={`${g.name} ${g.sub}`}>
              <span className="tile-art"><TileArt id={g.id} /></span>
              <span className="tile-label"><b>{g.name}</b><i>{g.sub}</i></span>
            </button>
          ))}
        </div>
      </div>
      <LevelButton level={saved.level} onChange={(level) => setSaved({ ...saved, level })} />
    </div>
  );
}

function SubScreen({ cat, onSub, saved, setSaved }: { cat: Cat; onSub: (s: Sub) => void; saved: Saved; setSaved: (s: Saved) => void }) {
  const subs = cat.sub ?? [];
  return (
    <div className="screen subs">
      <div className="band"><div className="band-title">{cat.name}</div></div>
      <div className="subs-grid" data-n={subs.length}>
        {subs.map((s) => <Tile key={s.id} id={s.id} label={s.name} color={s.color} dark={s.dark} size="big" onClick={() => onSub(s)} />)}
      </div>
      <LevelButton level={saved.level} onChange={(level) => setSaved({ ...saved, level })} />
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

function Quiz({ cat, sub, onDone, onHome, saved, setSaved }: { cat: Cat; sub?: Sub; onDone: () => void; onHome: () => void; saved: Saved; setSaved: (s: Saved) => void }) {
  const [init] = useState(() => {
    const pool = QUESTIONS.filter((q) => q.kat === cat.id && (!sub || sub.mix || q.pod === sub.id));
    const { picked, seen } = pickRoundLevel(pool, new Set(saved.seen), saved.level);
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
  const [wtab, setWtab] = useState<WTab>('c');
  const setSaved = useCallback((s: Saved) => { setSavedState(s); save(s); }, []);
  const go = useCallback((s: Screen) => setScreen((cur) => (JSON.stringify(cur) === JSON.stringify(s) ? cur : s)), []);
  const home = useCallback(() => setScreen({ n: 'start' }), []);
  const timer = usePlayTimer(saved.settings.limit);

  useEffect(() => { document.documentElement.dataset.calm = saved.settings.calm ? '1' : '0'; }, [saved.settings.calm]);

  const roundsToday = () => saved.days[today()] ?? 0;
  const afterReward = () => {
    const n = roundsToday(), lim = saved.settings.rounds;
    if (n >= lim) go({ n: 'sleep' });
    else if (saved.settings.breaks && n === 2) go({ n: 'break' });
    else go({ n: 'pick' });
  };
  let body;
  if (screen.n === 'start') body = <StartScreen onPlay={() => go(roundsToday() >= saved.settings.rounds ? { n: 'sleep' } : { n: 'pick' })} onDraw={() => go({ n: 'draw', key: Date.now() })} onWrite={() => go({ n: 'write' })} onForest={() => go({ n: 'forest' })} onParent={() => go({ n: 'parent' })} />;
  else if (screen.n === 'draw') body = <DrawScreen key={screen.key} editId={screen.id} onHome={home} onGallery={() => go({ n: 'gallery' })} />;
  else if (screen.n === 'gallery') body = <GalleryScreen onHome={home} onDraw={() => go({ n: 'draw', key: Date.now() })} onEdit={(id) => go({ n: 'draw', id, key: Date.now() })} />;
  else if (screen.n === 'write') body = <WritePick tab={wtab} setTab={setWtab} saved={saved} setSaved={setSaved} onPick={(t, i) => go({ n: 'trace', tab: t, idx: i, key: Date.now() })} onHome={home} />;
  else if (screen.n === 'trace') body = <TraceScreen key={screen.key} tab={screen.tab} start={screen.idx} saved={saved} setSaved={setSaved} onAll={() => go({ n: 'write' })} onHome={home} />;
  else if (screen.n === 'reward') body = <RewardScreen saved={saved} setSaved={setSaved} onNext={afterReward} onHome={home} />;
  else if (screen.n === 'break') body = <BreakScreen onNext={() => go({ n: roundsToday() >= saved.settings.rounds ? 'sleep' : 'pick' } as Screen)} onHome={home} />;
  else if (screen.n === 'sleep') body = <SleepScreen onHome={home} />;
  else if (screen.n === 'forest') body = <MyForestScreen saved={saved} onHome={home} />;
  else if (screen.n === 'parent') body = <ParentScreen saved={saved} setSaved={setSaved} onHome={home} used={timer.used} bonus={timer.bonus} />;
  else if (screen.n === 'pick') body = <PickScreen saved={saved} setSaved={setSaved} onGame={(g) => go({ n: 'game', kind: g.game, key: Date.now() })} onPick={(c) => (c.sub ? go({ n: 'sub', cat: c.id }) : c.ready ? go({ n: 'quiz', cat: c.id, key: Date.now() }) : go({ n: 'soon', cat: c.id }))} />;
  else if (screen.n === 'sub') body = <SubScreen cat={catById(screen.cat)} saved={saved} setSaved={setSaved} onSub={(s) => go(s.game ? { n: 'game', kind: s.game, key: Date.now() } : { n: 'quiz', cat: screen.cat, sub: s.id, key: Date.now() })} />;
  else if (screen.n === 'game') {
    const G = screen.kind === 'sestavi' ? SestaviGame : screen.kind === 'posasti' ? PosastiGame : SpominGame;
    body = <G key={screen.key} saved={saved} setSaved={setSaved} onDone={() => go({ n: 'reward' })} onHome={home} />;
  }
  else if (screen.n === 'soon') body = <SoonScreen cat={catById(screen.cat)} />;
  else body = (
    <Quiz key={screen.key} cat={catById(screen.cat)} sub={screen.sub ? subById(screen.sub) : undefined} saved={saved} setSaved={setSaved}
      onDone={() => go({ n: 'reward' })} onHome={home} />
  );

  return (
    <div className="app">
      <TimeBar rem={timer.rem} total={(saved.settings.limit + timer.bonus) * 60} />
      <div className="playfield">
        <Forest night={screen.n === 'sleep'} />
        {body}
        {(screen.n === 'pick' || screen.n === 'sub' || screen.n === 'soon') && <HomeButton onHome={home} />}
      </div>
      {timer.rem <= 0 && <TimeUp onExtend={timer.extend} />}
    </div>
  );
}
