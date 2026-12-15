import { Pik } from '../art/pik';
import { Svg } from '../art/parts';
import { LEVEL_NAMES } from '../logic/store';
import type { Level } from '../data/questions';

export function HomeButton({ onHome }: { onHome: () => void }) {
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

export function PikHero({ pose = 'greet' as 'greet' | 'think' | 'happy' | 'sleep' }) {
  return <div className="pik-hero"><Svg vb="0 0 200 200"><Pik pose={pose} /></Svg></div>;
}


const STAR = 'M12 2.2 L14.9 8.5 L21.8 9.3 L16.7 14 L18.1 20.8 L12 17.4 L5.9 20.8 L7.3 14 L2.2 9.3 L9.1 8.5Z';
/** Težavnost kot zvezdice: n polnih od treh. */
export function Stars({ n, h = 20 }: { n: number; h?: number }) {
  return (
    <svg viewBox="0 0 72 24" height={h} width={h * 3} aria-hidden="true">
      {[0, 1, 2].map((i) => <path key={i} className={i < n ? 'st on' : 'st'} d={STAR} transform={`translate(${i * 24} 0)`} fill={i < n ? '#FFD166' : '#fff'} fillOpacity={i < n ? 1 : 0.35} stroke={i < n ? '#B8860B' : 'none'} strokeWidth={1.2} strokeLinejoin="round" />)}
    </svg>
  );
}

/** Gumb za težavnost: en dotik zamenja stopnjo (LAHKO, SREDNJE, TEŽKO). */
export function LevelButton({ level, onChange, variant = 'float' }: { level: Level; onChange: (l: Level) => void; variant?: 'float' | 'tool' }) {
  const next = ((level % 3) + 1) as Level;
  return (
    <button className={variant === 'float' ? 'lvl-btn' : 'tool tlvl'} onClick={() => onChange(next)} aria-label={`TEŽAVNOST: ${LEVEL_NAMES[level]}. DOTAKNI SE ZA SPREMEMBO`}>
      <Stars n={level} h={variant === 'float' ? 20 : 22} />
      <span>{LEVEL_NAMES[level]}</span>
    </button>
  );
}
