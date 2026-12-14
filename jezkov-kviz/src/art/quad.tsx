import type { ReactNode } from 'react';
import { Eye, Shadow, shade, INK } from './parts';

/** Gradnik štirinožcev (pogled s strani, obrnjeni v desno). Tla so pri y = 172. */
export const G = 172;

export interface Geo {
  bx: number; by: number; rx: number; ry: number;
  hx: number; hy: number; hr: number; neck: number; clip: string; c: string; c2: string;
}

export interface Q {
  id: string;
  c: string; c2?: string; belly?: string;
  rx?: number; ry?: number; leg?: number; legW?: number; legC?: string; hoof?: string;
  bx?: number; hr?: number; neck?: number; hdx?: number; hdy?: number;
  snout?: { len?: number; h?: number; c?: string; nose?: string; dy?: number } | null;
  ear?: 'point' | 'floppy' | 'round' | 'long' | 'deer' | 'none';
  earC?: string; earIn?: string;
  tail?: 'short' | 'long' | 'bushy' | 'tuft' | 'pig' | 'cat' | 'none';
  tailC?: string; tailTip?: string;
  fluffy?: boolean; cheek?: boolean; noMouth?: boolean;
  back?: (g: Geo) => ReactNode;
  mid?: (g: Geo) => ReactNode;
  legMark?: (x: number, top: number, w: number) => ReactNode;
  top?: (g: Geo) => ReactNode;
  under?: (g: Geo) => ReactNode;
  tx?: number; sc?: number; neckW?: number;
}

export function Stripes({ g, color, n = 7, w = 5, skew = 3 }: { g: Geo; color: string; n?: number; w?: number; skew?: number }) {
  const out: ReactNode[] = [];
  for (let i = 0; i < n; i++) {
    const x = g.bx - g.rx + 6 + ((g.rx * 2 - 12) * (i + 0.5)) / n;
    out.push(
      <path key={i} d={`M${x} ${g.by - g.ry - 4} q${skew + 4} ${g.ry * 0.9} ${-skew} ${g.ry * 2 + 8}`} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" />,
    );
  }
  return <>{out}</>;
}

export function Spots({ pts, color }: { pts: [number, number, number][]; color: string }) {
  return (
    <>
      {pts.map(([x, y, r], i) => (
        <ellipse key={i} cx={x} cy={y} rx={r} ry={r * 0.82} fill={color} transform={`rotate(${(i * 37) % 60 - 30} ${x} ${y})`} />
      ))}
    </>
  );
}

export function Quad(o: Q) {
  const rx = o.rx ?? 48, ry = o.ry ?? 30, leg = o.leg ?? 32, lw = o.legW ?? 11;
  const bx = o.bx ?? 90;
  const by = G - leg - ry + 6;
  const c = o.c, c2 = o.c2 ?? shade(c, -0.18);
  const hr = o.hr ?? 24, neck = o.neck ?? 0;
  const hx = bx + rx * 0.78 + (o.hdx ?? 0);
  const hy = by - ry * 0.55 - neck + (o.hdy ?? 0);
  const clip = `b-${o.id}`;
  const g: Geo = { bx, by, rx, ry, hx, hy, hr, neck, clip, c, c2 };
  const legC = o.legC ?? c;
  const legFar = o.legC ? shade(o.legC, -0.15) : c2;
  const legTop = by + ry * 0.15;
  const legH = G - legTop;
  const near = [bx - rx * 0.62, bx + rx * 0.55];
  const far = [bx - rx * 0.27, bx + rx * 0.82];
  const legRect = (x: number, col: string, k: string) => (
    <g key={k}>
      <rect x={x - lw / 2} y={legTop} width={lw} height={legH} rx={Math.min(lw / 2, 7)} fill={col} />
      {o.hoof && <rect x={x - lw / 2} y={G - 7} width={lw} height={7} rx={3} fill={o.hoof} />}
      {o.legMark && o.legMark(x, legTop, lw)}
    </g>
  );

  // rep
  const tx0 = bx - rx + 4;
  const tc = o.tailC ?? c2;
  let tail: ReactNode = null;
  switch (o.tail ?? 'short') {
    case 'short': tail = <circle cx={tx0 - 2} cy={by - ry * 0.35} r={Math.max(5, ry * 0.2)} fill={o.tailTip ?? tc} />; break;
    case 'long': tail = <path d={`M${tx0} ${by - ry * 0.2} q-26 ${ry * 0.1} -26 ${ry * 0.9}`} fill="none" stroke={tc} strokeWidth={7} strokeLinecap="round" />; break;
    case 'cat': tail = <path d={`M${tx0} ${by - ry * 0.1} C${tx0 - 38} ${by} ${tx0 - 38} ${by - ry * 1.5} ${tx0 - 12} ${by - ry * 1.8}`} fill="none" stroke={tc} strokeWidth={8} strokeLinecap="round" />; break;
    case 'bushy': tail = (<g><ellipse cx={tx0 - 18} cy={by - ry * 0.25} rx={26} ry={13} transform={`rotate(-24 ${tx0 - 18} ${by - ry * 0.25})`} fill={tc} /><ellipse cx={tx0 - 34} cy={by - ry * 0.7} rx={11} ry={8} transform={`rotate(-30 ${tx0 - 34} ${by - ry * 0.7})`} fill={o.tailTip ?? '#fff'} /></g>); break;
    case 'tuft': tail = (<g><path d={`M${tx0} ${by - ry * 0.3} q-12 ${ry * 0.5} -9 ${ry * 1.5}`} fill="none" stroke={tc} strokeWidth={4.5} strokeLinecap="round" /><ellipse cx={tx0 - 9} cy={by + ry * 1.25} rx={6} ry={10} fill={o.tailTip ?? INK} /></g>); break;
    case 'pig': tail = <path d={`M${tx0} ${by - ry * 0.3} q-14 -2 -10 -12 q6 -8 -2 -10`} fill="none" stroke={tc} strokeWidth={5} strokeLinecap="round" />; break;
    case 'none': tail = null; break;
  }

  const sn = o.snout === null ? null : { len: 1, h: 1, dy: 0, nose: INK, ...(o.snout ?? {}) };
  const snCx = hx + hr * 0.64 + (sn ? hr * 0.12 * (sn.len - 1) * 1.4 : 0);
  const snCy = hy + hr * 0.34 + (sn?.dy ?? 0);
  const snRx = sn ? hr * 0.58 * sn.len : 0;
  const snRy = sn ? hr * 0.42 * sn.h : 0;
  const earC = o.earC ?? c2;

  let earBack: ReactNode = null, earFront: ReactNode = null;
  switch (o.ear ?? 'round') {
    case 'point':
      earBack = (<g>
        <path d={`M${hx + hr * 0.1} ${hy - hr * 0.7} L${hx + hr * 0.55} ${hy - hr * 1.6} L${hx + hr * 0.75} ${hy - hr * 0.55}Z`} fill={shade(earC, -0.12)} />
        <path d={`M${hx - hr * 0.6} ${hy - hr * 0.55} L${hx - hr * 0.3} ${hy - hr * 1.6} L${hx + hr * 0.25} ${hy - hr * 0.8}Z`} fill={earC} />
        {o.earIn && <path d={`M${hx - hr * 0.42} ${hy - hr * 0.7} L${hx - hr * 0.28} ${hy - hr * 1.3} L${hx + hr * 0.05} ${hy - hr * 0.85}Z`} fill={o.earIn} />}
      </g>);
      break;
    case 'round':
      earBack = (<g>
        <circle cx={hx + hr * 0.42} cy={hy - hr * 0.88} r={hr * 0.3} fill={shade(earC, -0.1)} />
        <circle cx={hx - hr * 0.38} cy={hy - hr * 0.88} r={hr * 0.34} fill={earC} />
        {o.earIn && <circle cx={hx - hr * 0.38} cy={hy - hr * 0.88} r={hr * 0.17} fill={o.earIn} />}
      </g>);
      break;
    case 'long':
      earBack = (<g>
        <ellipse cx={hx + hr * 0.05} cy={hy - hr * 1.75} rx={hr * 0.22} ry={hr * 0.95} transform={`rotate(12 ${hx + hr * 0.05} ${hy - hr * 0.8})`} fill={shade(earC, -0.12)} />
        <ellipse cx={hx - hr * 0.4} cy={hy - hr * 1.7} rx={hr * 0.26} ry={hr * 1.0} transform={`rotate(-12 ${hx - hr * 0.4} ${hy - hr * 0.8})`} fill={earC} />
        {o.earIn && <ellipse cx={hx - hr * 0.4} cy={hy - hr * 1.7} rx={hr * 0.12} ry={hr * 0.75} transform={`rotate(-12 ${hx - hr * 0.4} ${hy - hr * 0.8})`} fill={o.earIn} />}
      </g>);
      break;
    case 'deer':
      earBack = (<g>
        <ellipse cx={hx + hr * 0.35} cy={hy - hr * 1.1} rx={hr * 0.22} ry={hr * 0.55} transform={`rotate(18 ${hx + hr * 0.35} ${hy - hr * 0.7})`} fill={shade(earC, -0.12)} />
        <ellipse cx={hx - hr * 0.35} cy={hy - hr * 1.15} rx={hr * 0.26} ry={hr * 0.62} transform={`rotate(-28 ${hx - hr * 0.35} ${hy - hr * 0.7})`} fill={earC} />
        {o.earIn && <ellipse cx={hx - hr * 0.35} cy={hy - hr * 1.15} rx={hr * 0.12} ry={hr * 0.42} transform={`rotate(-28 ${hx - hr * 0.35} ${hy - hr * 0.7})`} fill={o.earIn} />}
      </g>);
      break;
    case 'floppy':
      earFront = <ellipse cx={hx - hr * 0.3} cy={hy - hr * 0.02} rx={hr * 0.34} ry={hr * 0.72} transform={`rotate(10 ${hx - hr * 0.3} ${hy - hr * 0.5})`} fill={earC} />;
      break;
    case 'none': break;
  }

  const nr = Math.max(3.4, hr * 0.15);
  const sc = o.sc ?? 1.15;
  const dx = o.tx ?? 0;

  return (
    <g transform={`translate(${dx + (100 - 100 * sc)} ${172 - 172 * sc}) scale(${sc})`}>
      <Shadow cx={bx + 6} rx={rx + 16} />
      {o.under && o.under(g)}
      {o.back && o.back(g)}
      {tail}
      {legRect(far[0], legFar, 'f0')}
      {legRect(far[1], legFar, 'f1')}
      <defs><clipPath id={clip}><ellipse cx={bx} cy={by} rx={rx} ry={ry} /></clipPath></defs>
      {o.fluffy ? (
        <g>
          {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => {
            const a = (i / 10) * Math.PI * 2;
            return <circle key={i} cx={bx + Math.cos(a) * rx * 0.82} cy={by + Math.sin(a) * ry * 0.78} r={ry * 0.5} fill={c} />;
          })}
          <ellipse cx={bx} cy={by} rx={rx * 0.9} ry={ry * 0.85} fill={c} />
          <circle cx={bx - rx * 0.3} cy={by - ry * 0.2} r={ry * 0.32} fill={shade(c, -0.07)} />
          <circle cx={bx + rx * 0.25} cy={by + ry * 0.25} r={ry * 0.28} fill={shade(c, -0.07)} />
        </g>
      ) : (
        <g>
          <ellipse cx={bx} cy={by} rx={rx} ry={ry} fill={c} />
          {o.belly && (
            <g clipPath={`url(#${clip})`}>
              <ellipse cx={bx} cy={by + ry * 0.62} rx={rx * 0.95} ry={ry * 0.55} fill={o.belly} />
            </g>
          )}
        </g>
      )}
      {o.mid && <g clipPath={`url(#${clip})`}>{o.mid(g)}</g>}
      {neck > 0 && (
        <path d={`M${bx + rx * 0.5} ${by - ry * 0.2} L${hx - hr * 0.1} ${hy + hr * 0.3}`} stroke={c} strokeWidth={hr * (o.neckW ?? 0.95)} strokeLinecap="round" fill="none" />
      )}
      {legRect(near[0], legC, 'n0')}
      {legRect(near[1], legC, 'n1')}
      {earBack}
      <circle cx={hx} cy={hy} r={hr} fill={c} />
      {sn && (
        <g>
          <ellipse cx={snCx} cy={snCy} rx={snRx} ry={snRy} fill={sn.c ?? shade(c, 0.35)} />
          <circle cx={snCx + snRx * 0.78} cy={snCy - snRy * 0.3} r={Math.max(2.6, hr * 0.14)} fill={sn.nose} />
          {!o.noMouth && <path d={`M${snCx + snRx * 0.5} ${snCy + snRy * 0.45} q${-snRx * 0.35} ${snRy * 0.35} ${-snRx * 0.7} ${snRy * 0.1}`} fill="none" stroke={INK} strokeWidth={1.8} strokeLinecap="round" opacity={0.75} />}
        </g>
      )}
      {o.cheek && <ellipse cx={hx + hr * 0.05} cy={hy + hr * 0.42} rx={hr * 0.2} ry={hr * 0.14} fill="#F4978E" opacity={0.55} />}
      {earFront}
      <Eye x={hx + hr * 0.3} y={hy - hr * 0.18} r={nr} />
      {o.top && o.top(g)}
    </g>
  );
}
