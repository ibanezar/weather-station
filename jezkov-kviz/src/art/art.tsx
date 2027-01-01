import type { ReactNode } from 'react';
import { ANIMALS } from './index';
import { THINGS, Bubble, Dots } from './things';
import { THINGS2, F } from './things2';
import { HEROES } from './things3';
import { DRAWABLE } from './things4';
import { MONSTERS } from './posasti';
import { Svg, INK } from './parts';
import bbox from './bbox.json';
import { Portrait } from './portrait';
import { isWho } from '../data/family';

const ALL: Record<string, () => ReactNode> = { ...THINGS, ...THINGS2, ...HEROES, ...DRAWABLE };
const SCENES = new Set(['led', 'puscava', 'dzungla', 'dan', 'zima', 'poletje', 'gozd', 'ladja', 'morje', 'cesta', 'jutro', 'opoldne', 'razgled', 'prehod', 'ovinek', 'med-avti', 'letalo', 'colnic', 'tir', 'stena', 'nebo', 'mesto', 'vesolje', 'pod-zemljo', 'letenje', 'oblak', 'sneg']);

/** Mala skupina pik (za računanje). */
function DotGroup({ n, cx, cy, r }: { n: number; cx: number; cy: number; r: number }) {
  const cols = n <= 2 ? n : n <= 4 ? 2 : 3;
  const rows = Math.ceil(n / cols);
  const gap = r * 2.6;
  const out: ReactNode[] = [];
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / cols), col = i % cols;
    const inRow = row === rows - 1 ? n - row * cols : cols;
    out.push(<circle key={i} cx={cx - ((inRow - 1) * gap) / 2 + col * gap} cy={cy - ((rows - 1) * gap) / 2 + row * gap} r={r} fill={['#F29E4C', '#5BA8D9'][i % 2]} />);
  }
  return <g>{out}</g>;
}

/** Računi s pikami: `2+1`, `5-2`, `4+4`, `6>` (kaj pride za). */
function Expr({ s }: { s: string }) {
  const m = s.match(/^(\d+)([+-])(\d+)$/);
  if (m) {
    const [a, op, b] = [+m[1], m[2], +m[3]];
    return (
      <g>
        <DotGroup n={a} cx={46} cy={90} r={a > 4 ? 9 : 11} />
        <path d={op === '+' ? 'M88 90 H112 M100 78 V102' : 'M88 90 H112'} stroke={INK} strokeWidth={8} strokeLinecap="round" />
        <DotGroup n={b} cx={154} cy={90} r={b > 4 ? 9 : 11} />
        <text x={100} y={172} textAnchor="middle" fontFamily={F} fontWeight={900} fontSize={52} fill={INK}>= ?</text>
      </g>
    );
  }
  const g = s.match(/^(\d+)>$/);
  const n = g ? +g[1] : 0;
  return (
    <g>
      <DotGroup n={n} cx={60} cy={100} r={11} />
      <path d="M112 100 H148 M136 84 L152 100 L136 116" fill="none" stroke={INK} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" />
      <text x={170} y={118} textAnchor="middle" fontFamily={F} fontWeight={900} fontSize={60} fill={INK}>?</text>
    </g>
  );
}

function Letter({ ch }: { ch: string }) {
  return (
    <g>
      <rect x={36} y={36} width={128} height={128} rx={30} fill="#5BA8D9" />
      <rect x={36} y={140} width={128} height={24} rx={12} fill="#000" opacity={0.12} />
      <text x={100} y={128} textAnchor="middle" fontFamily={F} fontWeight={900} fontSize={96} fill="#fff">{ch.toLocaleUpperCase('sl-SI')}</text>
    </g>
  );
}

/** Barvni vzorec (en krog ali dve polovici). */
function Swatch({ c }: { c: string }) {
  const [a, b] = c.split('|');
  return (
    <g>
      <clipPath id={`sw-${a}-${b ?? ''}`.replace(/#/g, '')}><circle cx={100} cy={100} r={64} /></clipPath>
      {b ? (
        <g clipPath={`url(#${`sw-${a}-${b}`.replace(/#/g, '')})`}><rect x={36} y={36} width={64} height={128} fill={a} /><rect x={100} y={36} width={64} height={128} fill={b} /></g>
      ) : (
        <circle cx={100} cy={100} r={64} fill={a} />
      )}
      <circle cx={100} cy={100} r={64} fill="none" stroke="#2F3E46" strokeWidth={5} opacity={0.35} />
      <ellipse cx={74} cy={72} rx={16} ry={9} fill="#fff" opacity={0.45} transform="rotate(-35 74 72)" />
    </g>
  );
}

/** Ena sličica po kodi: `pes` (žival), `t:med` (predmet), `b:AV AV!` (zvok), `n:4` (pike),
 *  `e:2+1` (račun s pikami), `l:S` (črka), `sw:#3FAE5A` (barva), `p:izak` (portret družinskega člana), `m:zelena` (pošast za igro SPOMIN). */
export function Art({ id, size, title }: { id: string; size?: number | string; title?: string }) {
  let body: ReactNode = null;
  let vb = '0 0 200 200';
  if (id.startsWith('b:')) body = <Bubble text={id.slice(2)} />;
  else if (id.startsWith('n:')) body = <Dots n={parseInt(id.slice(2), 10)} />;
  else if (id.startsWith('e:')) body = <Expr s={id.slice(2)} />;
  else if (id.startsWith('l:')) body = <Letter ch={id.slice(2)} />;
  else if (id.startsWith('sw:')) body = <Swatch c={id.slice(3)} />;
  else if (id.startsWith('p:')) { const w = id.slice(2); body = isWho(w) ? <Portrait who={w} /> : null; }
  else if (id.startsWith('m:')) body = MONSTERS[id.slice(2)]?.() ?? null;
  else if (id.startsWith('t:')) {
    const key = id.slice(2);
    const draw = ALL[key];
    body = draw ? draw() : null;
    if (SCENES.has(key)) {
      body = (
        <g>
          <clipPath id={`sc-${key}`}><rect x={4} y={4} width={192} height={192} rx={26} /></clipPath>
          <g clipPath={`url(#sc-${key})`}>{body}</g>
        </g>
      );
    }
  } else {
    const draw = ANIMALS[id];
    body = draw ? draw() : null;
    vb = fitBox(id);
  }
  return <Svg size={size} title={title} vb={vb}>{body}</Svg>;
}

export const THING_IDS = Object.keys(ALL);

export function artExists(id: string): boolean {
  if (id.startsWith('p:')) return isWho(id.slice(2));
  if (id.startsWith('m:')) return id.slice(2) in MONSTERS;
  if (/^(b|n|e|l|sw):/.test(id)) return true;
  if (id.startsWith('t:')) return id.slice(2) in ALL;
  return id in ANIMALS;
}

/** Kvadratni okvir tesno okoli živali (izmerjeno enkrat z getBBox), da je žival v sličici čim večja. */
function fitBox(id: string): string {
  const b = (bbox as Record<string, number[]>)[id];
  if (!b) return '0 0 200 200';
  const [x, y, w, h] = b;
  const side = Math.max(w, h) + 14;
  const cx = x + w / 2, cy = y + h / 2;
  return `${(cx - side / 2).toFixed(1)} ${(cy - side / 2).toFixed(1)} ${side.toFixed(1)} ${side.toFixed(1)}`;
}
