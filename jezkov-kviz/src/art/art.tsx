import type { ReactNode } from 'react';
import { ANIMALS } from './index';
import { THINGS, Bubble, Dots } from './things';
import { Svg } from './parts';
import bbox from './bbox.json';

const SCENES = new Set(['led', 'puscava', 'dzungla']);

/** Ena sličica po kodi: `pes` (žival), `t:med` (predmet), `b:AV AV!` (zvok), `n:4` (pike). */
export function Art({ id, size, title }: { id: string; size?: number | string; title?: string }) {
  let body: ReactNode = null;
  let vb = '0 0 200 200';
  if (id.startsWith('b:')) body = <Bubble text={id.slice(2)} />;
  else if (id.startsWith('n:')) body = <Dots n={parseInt(id.slice(2), 10)} />;
  else if (id.startsWith('t:')) {
    const key = id.slice(2);
    const draw = THINGS[key];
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

export function artExists(id: string): boolean {
  if (id.startsWith('b:') || id.startsWith('n:')) return true;
  if (id.startsWith('t:')) return id.slice(2) in THINGS;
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
