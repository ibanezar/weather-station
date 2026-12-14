import { Pik } from '../art/pik';
import { Svg } from '../art/parts';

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

