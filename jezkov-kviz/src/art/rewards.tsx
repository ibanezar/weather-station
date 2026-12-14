import type { ReactNode } from 'react';
import { Eye, Shadow, INK, shade } from './parts';

/** Nagrade za gozd: gliva, cvet, ptica (vsaka v treh barvah). Lastna SVG, viewBox 0 0 100 100, tla pri y = 92. */
export type RewardKind = 'gliva' | 'cvet' | 'ptica';
export const KINDS: { id: RewardKind; label: string }[] = [
  { id: 'gliva', label: 'GLIVA' },
  { id: 'cvet', label: 'CVET' },
  { id: 'ptica', label: 'PTICA' },
];

const CAPS = ['#E8574A', '#F29E4C', '#9B7BD1'];
const PETALS = ['#F48FB1', '#FFD166', '#7FB8E6'];
const BIRDS = ['#E8574A', '#5BA8D9', '#FFD166'];

function Gliva({ v }: { v: number }): ReactNode {
  const c = CAPS[v % 3];
  return (
    <g>
      <Shadow cx={50} cy={91} rx={30} />
      <path d="M38 58 H62 L65 86 Q65 91 60 91 H40 Q35 91 35 86Z" fill="#F6E1BE" />
      <path d="M38 58 H62 L63 66 H37Z" fill="#E8CFA2" />
      <path d="M10 60 Q10 14 50 14 Q90 14 90 60 Q70 68 50 68 Q30 68 10 60Z" fill={c} />
      <path d="M14 56 Q50 66 86 56" fill="none" stroke={shade(c, -0.2)} strokeWidth={3} strokeLinecap="round" opacity={0.5} />
      <circle cx={34} cy={36} r={7.5} fill="#fff" /><circle cx={60} cy={28} r={6} fill="#fff" /><circle cx={72} cy={48} r={5.5} fill="#fff" /><circle cx={24} cy={52} r={4.5} fill="#fff" /><circle cx={48} cy={50} r={4} fill="#fff" />
      <Eye x={44} y={77} r={3.4} /><Eye x={57} y={77} r={3.4} />
      <path d="M46 83 Q50.5 87 55 83" fill="none" stroke={INK} strokeWidth={2.2} strokeLinecap="round" />
    </g>
  );
}

function Cvet({ v }: { v: number }): ReactNode {
  const c = PETALS[v % 3];
  const mid = v % 3 === 1 ? '#F29E4C' : '#FFD166';
  const petals = Array.from({ length: 6 }, (_, i) => {
    const a = (i / 6) * Math.PI * 2 - Math.PI / 2;
    return <circle key={i} cx={50 + Math.cos(a) * 19} cy={34 + Math.sin(a) * 19} r={12.5} fill={c} />;
  });
  return (
    <g>
      <Shadow cx={50} cy={91} rx={22} />
      <path d="M50 52 Q46 72 50 91" fill="none" stroke="#4F9D69" strokeWidth={5.5} strokeLinecap="round" />
      <path d="M49 74 Q30 70 26 56 Q44 56 49 74Z" fill="#5FB67E" />
      <path d="M51 80 Q70 76 74 62 Q56 62 51 80Z" fill="#4F9D69" />
      {petals}
      <circle cx={50} cy={34} r={11.5} fill={mid} />
      <Eye x={46} y={33} r={2.6} /><Eye x={55} y={33} r={2.6} />
      <path d="M46 39 Q50.5 43 55 39" fill="none" stroke={INK} strokeWidth={2} strokeLinecap="round" />
    </g>
  );
}

function Ptica({ v }: { v: number }): ReactNode {
  const c = BIRDS[v % 3];
  const belly = v % 3 === 0 ? '#F6D9AE' : v % 3 === 1 ? '#F1F5F8' : '#FFF1C2';
  return (
    <g>
      <Shadow cx={50} cy={91} rx={28} />
      <path d="M26 66 L6 74 L12 62 L4 56 L28 56Z" fill={shade(c, -0.18)} />
      <path d="M44 84 V91 M58 84 V91 M40 91 H48 M54 91 H62" fill="none" stroke="#C98F56" strokeWidth={3.4} strokeLinecap="round" />
      <ellipse cx={50} cy={64} rx={28} ry={23} fill={c} />
      <ellipse cx={55} cy={72} rx={18} ry={13} fill={belly} />
      <circle cx={68} cy={40} r={16} fill={c} />
      <path d="M82 36 L96 42 L82 47Z" fill="#F29E4C" />
      <Eye x={72} y={37} r={4.2} />
      <ellipse cx={64} cy={46} rx={4} ry={2.6} fill="#F4978E" opacity={0.6} />
      <path d="M26 58 Q40 46 56 58 Q46 76 30 70Z" fill={shade(c, -0.14)} />
      <path d="M32 60 Q42 56 50 61" fill="none" stroke={shade(c, 0.3)} strokeWidth={2.2} strokeLinecap="round" opacity={0.7} />
    </g>
  );
}

export function Reward({ kind, v = 0 }: { kind: RewardKind; v?: number }) {
  return (
    <svg viewBox="0 0 100 100" width="100%" height="100%" aria-hidden="true" focusable="false">
      {kind === 'gliva' ? <Gliva v={v} /> : kind === 'cvet' ? <Cvet v={v} /> : <Ptica v={v} />}
    </svg>
  );
}
