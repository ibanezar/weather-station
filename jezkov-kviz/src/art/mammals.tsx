import type { ReactNode } from 'react';
import { Quad, Stripes, Spots, G, type Q, type Geo } from './quad';
import { Eye, Shadow, Blush, INK } from './parts';

const q = (o: Q) => () => <Quad {...o} />;

// ---------- domače ----------
const PES: Q = {
  id: 'pes', c: '#D9A25E', belly: '#F2DCB8', rx: 46, ry: 27, leg: 32, legW: 11, hr: 25, ear: 'floppy', earC: '#8A5A2E',
  snout: { len: 0.95, c: '#F4E2C0' }, tail: 'long', tailC: '#C98E4C', cheek: true,
  mid: (g) => <Spots pts={[[g.bx - 8, g.by - 12, 13], [g.bx + 22, g.by + 6, 9]]} color="#B77D45" />,
  top: (g) => <path d={`M${g.hx + g.hr * 0.45} ${g.hy + g.hr * 0.62} q${g.hr * 0.14} ${g.hr * 0.36} ${g.hr * 0.34} ${g.hr * 0.32}`} fill="none" stroke="#F29E9A" strokeWidth={4} strokeLinecap="round" />,
};
const MACKA: Q = {
  id: 'macka', c: '#F2A45A', belly: '#FFE9CC', rx: 42, ry: 25, leg: 28, legW: 10, hr: 24, ear: 'point', earIn: '#F4A9A0',
  snout: { len: 0.55, h: 0.7, c: '#FFE9CC', nose: '#E8837F' }, tail: 'cat', tailC: '#E58E3D', cheek: true,
  mid: (g) => <Stripes g={g} color="#D9782C" n={6} w={4.5} />,
  top: (g) => (
    <g stroke={INK} strokeWidth={1.6} strokeLinecap="round" opacity={0.7}>
      <path d={`M${g.hx + g.hr * 0.55} ${g.hy + g.hr * 0.32} l${g.hr * 0.7} -3 M${g.hx + g.hr * 0.55} ${g.hy + g.hr * 0.42} l${g.hr * 0.72} 4`} />
    </g>
  ),
};
const KRAVA: Q = {
  id: 'krava', c: '#FBF4E6', c2: '#E3D6BE', belly: '#EFE3CB', rx: 54, ry: 33, leg: 32, legW: 13, hoof: '#4A4038', hr: 25, ear: 'none',
  snout: { len: 0.95, h: 1.05, c: '#F4B6B0', nose: '#C9736F' }, tail: 'tuft', tailC: '#E3D6BE', tailTip: '#3F3A36',
  mid: (g) => <Spots pts={[[g.bx - 22, g.by - 10, 17], [g.bx + 20, g.by - 2, 14], [g.bx - 2, g.by + 20, 10]]} color="#3F3A36" />,
  under: (g) => <ellipse cx={g.bx - g.rx * 0.1} cy={g.by + g.ry * 0.85} rx={12} ry={9} fill="#F4B6B0" />,
  top: (g) => (
    <g>
      <path d={`M${g.hx - 6} ${g.hy - g.hr * 0.8} q-6 -14 -2 -18 M${g.hx + 8} ${g.hy - g.hr * 0.85} q4 -14 10 -14`} fill="none" stroke="#EAD79E" strokeWidth={6} strokeLinecap="round" />
      <ellipse cx={g.hx - g.hr * 0.55} cy={g.hy - g.hr * 0.25} rx={g.hr * 0.36} ry={g.hr * 0.2} transform={`rotate(-20 ${g.hx - g.hr * 0.55} ${g.hy - g.hr * 0.25})`} fill="#3F3A36" />
      <ellipse cx={g.hx - g.hr * 0.1} cy={g.hy - g.hr * 0.55} rx={g.hr * 0.38} ry={g.hr * 0.3} fill="#3F3A36" />
      <Eye x={g.hx + g.hr * 0.3} y={g.hy - g.hr * 0.12} r={3.8} />
    </g>
  ),
};
const OVCA: Q = {
  id: 'ovca', c: '#F5EFE2', fluffy: true, rx: 44, ry: 30, leg: 30, legW: 7, legC: '#4A423C', hr: 20, ear: 'floppy', earC: '#4A423C', bx: 86,
  snout: { len: 0.8, h: 0.9, c: '#5A5048', nose: '#2F3E46' }, tail: 'short', tailC: '#F5EFE2',
  top: (g) => (
    <g>
      <circle cx={g.hx - 6} cy={g.hy - g.hr * 0.95} r={9} fill="#F5EFE2" />
      <circle cx={g.hx + 6} cy={g.hy - g.hr * 0.98} r={8} fill="#F5EFE2" />
      <circle cx={g.hx - 16} cy={g.hy - g.hr * 0.7} r={8} fill="#F5EFE2" />
    </g>
  ),
};
const KONJ: Q = {
  id: 'konj', c: '#B8763D', belly: '#C98A52', rx: 50, ry: 28, leg: 50, legW: 9, hoof: '#3B2A24', hr: 21, neck: 26, hdx: 8, neckW: 1.25, sc: 1.0, ear: 'point', earC: '#9A5F2E',
  snout: { len: 1.6, h: 1.05, c: '#C98A52', nose: '#3B2A24' }, tail: 'long', tailC: '#3B2A24', noMouth: true,
  back: (g) => <path d={`M${g.bx + g.rx * 0.35} ${g.by - g.ry * 0.9} Q${g.hx - 10} ${g.hy - g.hr * 1.5} ${g.hx - 4} ${g.hy - g.hr} L${g.hx - 12} ${g.hy + g.hr * 0.6} Q${g.bx + g.rx * 0.2} ${g.by - g.ry * 0.2} ${g.bx + g.rx * 0.3} ${g.by - g.ry * 0.5}Z`} fill="#3B2A24" />,
  top: (g) => <path d={`M${g.hx + g.hr * 0.1} ${g.hy - g.hr * 0.8} q${g.hr * 0.5} ${g.hr * 0.5} ${g.hr * 1.2} ${g.hr * 1.0}`} fill="none" stroke="#F7EEDD" strokeWidth={4.5} strokeLinecap="round" />,
};
const PRASIC: Q = {
  id: 'prasic', c: '#F6B7B0', belly: '#F9CBC5', rx: 50, ry: 34, leg: 18, legW: 12, hoof: '#E58E88', hr: 25, ear: 'floppy', earC: '#EE9C95', bx: 88,
  snout: { len: 0.72, h: 1.05, c: '#F29E9A', nose: '#B8605C' }, tail: 'pig', tailC: '#EE9C95', cheek: true, noMouth: true,
  top: (g) => {
    const sx = g.hx + g.hr * 0.64 + g.hr * 0.12 * (0.72 - 1) * 1.4;
    return <g fill="#B8605C"><circle cx={sx + g.hr * 0.2} cy={g.hy + g.hr * 0.24} r={2.4} /><circle cx={sx + g.hr * 0.2} cy={g.hy + g.hr * 0.5} r={2.4} /></g>;
  },
};
const LISICA: Q = {
  id: 'lisica', c: '#E8742F', belly: '#FFF3E0', rx: 42, ry: 24, leg: 34, legW: 8, legC: '#E8742F', hoof: '#3B2A24', hr: 22, ear: 'point', earC: '#E8742F', earIn: '#3B2A24',
  snout: { len: 1.25, h: 0.7, c: '#FFF3E0', nose: '#2F3E46' }, tail: 'bushy', tailC: '#E8742F', tailTip: '#FFF8EC',
  top: (g) => <path d={`M${g.hx - g.hr * 0.1} ${g.hy + g.hr * 0.55} q${g.hr * 0.5} ${g.hr * 0.6} ${g.hr * 1.0} ${g.hr * 0.25} q${-g.hr * 0.4} ${g.hr * 0.5} ${-g.hr * 1.0} ${g.hr * 0.25}Z`} fill="#FFF3E0" opacity={0.9} />,
};
const SRNA: Q = {
  id: 'srna', c: '#B98550', belly: '#F3E3C8', rx: 38, ry: 22, leg: 52, legW: 6.5, hoof: '#4A3426', hr: 16, neck: 20, hdx: 4, ear: 'deer', earIn: '#F3E3C8',
  snout: { len: 1.15, h: 0.8, c: '#E9D4B2', nose: '#2F3E46' }, tail: 'short', tailC: '#FFF8EC',
  mid: (g) => <ellipse cx={g.bx - g.rx * 0.88} cy={g.by - g.ry * 0.1} rx={9} ry={14} fill="#FFF3E0" />,
};
const JELEN: Q = {
  id: 'jelen', c: '#8E5B34', belly: '#C99B6A', rx: 44, ry: 26, leg: 52, legW: 8, hoof: '#3B2A24', hr: 18, neck: 24, hdx: 5, neckW: 1.1, sc: 1.05, ear: 'deer', earIn: '#C99B6A',
  snout: { len: 1.2, h: 0.85, c: '#B98550', nose: '#2F3E46' }, tail: 'short', tailC: '#C99B6A',
  top: (g) => (
    <g stroke="#EAD7AA" strokeWidth={4.5} strokeLinecap="round" fill="none">
      <path d={`M${g.hx - 4} ${g.hy - g.hr * 0.8} l-3 -22 M${g.hx - 5} ${g.hy - g.hr * 1.4} l-10 -6 M${g.hx - 4} ${g.hy - g.hr * 1.05} l9 -9`} />
      <path d={`M${g.hx + 7} ${g.hy - g.hr * 0.8} l5 -20 M${g.hx + 9} ${g.hy - g.hr * 1.3} l10 -5`} />
    </g>
  ),
  under: (g) => <ellipse cx={g.hx - 8} cy={g.hy + g.hr * 0.9} rx={g.hr * 0.9} ry={g.hr * 0.6} fill="#6E4524" />,
};
const MEDVED: Q = {
  id: 'medved', c: '#7A5230', belly: '#8E6339', rx: 52, ry: 36, leg: 24, legW: 18, hoof: '#4A2E1B', hr: 28, ear: 'round', earC: '#7A5230', earIn: '#C9A27A', bx: 86,
  snout: { len: 0.85, h: 0.95, c: '#C9A27A', nose: '#2F3E46' }, tail: 'short', tailC: '#7A5230', cheek: true,
};
const POLAR: Q = { ...MEDVED, id: 'polar', c: '#F4F1EA', belly: '#E8E4D8', hoof: '#C9C5B8', earC: '#F4F1EA', earIn: '#E8C9C0', snout: { len: 0.85, h: 0.95, c: '#EDE9DD', nose: '#2F3E46' }, tailC: '#F4F1EA', c2: '#DAD6C8' };
const JAZBEC: Q = {
  id: 'jazbec', c: '#8A9097', belly: '#6E747B', rx: 50, ry: 24, leg: 14, legW: 14, legC: '#3F4448', hoof: '#2F3E46', hr: 21, ear: 'round', earC: '#3F4448', earIn: '#E9E9E9', bx: 86,
  snout: { len: 1.4, h: 0.7, c: '#F1F1EF', nose: '#2F3E46' }, tail: 'short', tailC: '#8A9097',
  top: (g) => (
    <g>
      <path d={`M${g.hx - g.hr * 0.7} ${g.hy - g.hr * 0.55} L${g.hx + g.hr * 0.9} ${g.hy + g.hr * 0.3} L${g.hx + g.hr * 0.7} ${g.hy + g.hr * 0.5} L${g.hx - g.hr * 0.8} ${g.hy - g.hr * 0.2}Z`} fill="#2F3338" opacity={0.0} />
      <path d={`M${g.hx - g.hr * 0.3} ${g.hy - g.hr * 0.95} Q${g.hx + g.hr * 0.4} ${g.hy - g.hr * 0.1} ${g.hx + g.hr * 0.9} ${g.hy + g.hr * 0.52}`} fill="none" stroke="#2F3338" strokeWidth={g.hr * 0.38} strokeLinecap="round" />
      <path d={`M${g.hx - g.hr * 0.3} ${g.hy - g.hr * 0.95} Q${g.hx + g.hr * 0.4} ${g.hy - g.hr * 0.1} ${g.hx + g.hr * 0.9} ${g.hy + g.hr * 0.52}`} fill="none" stroke="#F4F4F2" strokeWidth={g.hr * 0.12} strokeLinecap="round" />
      <Eye x={g.hx + g.hr * 0.3} y={g.hy - g.hr * 0.12} r={3.2} color="#fff" />
    </g>
  ),
};
const LEV: Q = {
  id: 'lev', c: '#E2A84C', belly: '#F2D49B', rx: 46, ry: 27, leg: 34, legW: 12, hr: 20, ear: 'round', earC: '#E2A84C', earIn: '#F2D49B', hdx: 2,
  snout: { len: 0.75, h: 0.8, c: '#F2D49B', nose: '#C9736F' }, tail: 'tuft', tailC: '#D1923A', tailTip: '#8A4F22',
  back: (g) => (
    <g fill="#8A4F22">
      {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => {
        const a = (i / 9) * Math.PI * 2;
        return <circle key={i} cx={g.hx - 4 + Math.cos(a) * g.hr * 1.15} cy={g.hy + 2 + Math.sin(a) * g.hr * 1.15} r={g.hr * 0.5} />;
      })}
      <circle cx={g.hx - 4} cy={g.hy + 2} r={g.hr * 1.2} fill="#A8622C" />
    </g>
  ),
};
const TIGER: Q = {
  id: 'tiger', c: '#F2A04A', belly: '#FFF1DA', rx: 48, ry: 27, leg: 32, legW: 12, hr: 24, ear: 'round', earC: '#F2A04A', earIn: '#FFF1DA',
  snout: { len: 0.7, h: 0.8, c: '#FFF1DA', nose: '#E8837F' }, tail: 'cat', tailC: '#E58E3D', cheek: true,
  mid: (g) => <Stripes g={g} color="#2F3338" n={8} w={5} />,
  legMark: (x, top, w) => <g fill="#2F3338"><rect x={x - w / 2} y={top + 24} width={w} height={3.5} /><rect x={x - w / 2} y={top + 38} width={w} height={3.5} /></g>,
  top: (g) => (
    <g stroke="#2F3338" strokeWidth={3.2} strokeLinecap="round" fill="none">
      <path d={`M${g.hx - g.hr * 0.2} ${g.hy - g.hr * 0.95} l0 ${g.hr * 0.35} M${g.hx + g.hr * 0.2} ${g.hy - g.hr * 0.9} l0 ${g.hr * 0.3} M${g.hx - g.hr * 0.9} ${g.hy} l${g.hr * 0.4} ${g.hr * 0.05} M${g.hx - g.hr * 0.85} ${g.hy + g.hr * 0.3} l${g.hr * 0.4} 0`} />
    </g>
  ),
};
const PUMA: Q = {
  id: 'puma', c: '#C9A073', belly: '#EBD5B5', rx: 46, ry: 24, leg: 32, legW: 11, hr: 21, ear: 'round', earC: '#C9A073', earIn: '#EBD5B5',
  snout: { len: 0.7, h: 0.75, c: '#EBD5B5', nose: '#C9736F' }, tail: 'cat', tailC: '#B58A5C', tailTip: '#4A3A2C', cheek: true,
};
const GEPARD: Q = {
  id: 'gepard', c: '#EBC468', belly: '#FFF1D0', rx: 46, ry: 20, leg: 48, legW: 8, hr: 16, neck: 6, ear: 'round', earC: '#EBC468', earIn: '#FFF1D0',
  snout: { len: 0.7, h: 0.8, c: '#FFF1D0', nose: '#2F3E46' }, tail: 'cat', tailC: '#EBC468',
  mid: (g) => <Spots pts={[[g.bx - 34, g.by - 6, 3.4], [g.bx - 24, g.by + 6, 3.4], [g.bx - 14, g.by - 10, 3.4], [g.bx - 2, g.by + 3, 3.4], [g.bx + 10, g.by - 8, 3.4], [g.bx + 20, g.by + 7, 3.4], [g.bx + 32, g.by - 5, 3.4], [g.bx - 30, g.by + 12, 3], [g.bx + 4, g.by + 14, 3]]} color="#3A3330" />,
  top: (g) => <path d={`M${g.hx + g.hr * 0.3} ${g.hy - g.hr * 0.05} Q${g.hx + g.hr * 0.25} ${g.hy + g.hr * 0.6} ${g.hx + g.hr * 0.5} ${g.hy + g.hr * 0.75}`} stroke="#3A3330" strokeWidth={2.6} fill="none" strokeLinecap="round" />,
};
const ZEBRA: Q = {
  id: 'zebra', c: '#FAF6EC', c2: '#DDD6C4', belly: '#EFE9D8', rx: 48, ry: 27, leg: 48, legW: 10, hoof: '#2F3338', hr: 20, neck: 18, hdx: 4, ear: 'point', earC: '#2F3338',
  snout: { len: 1.6, h: 0.95, c: '#4A4A4A', nose: '#1F2326' }, tail: 'tuft', tailC: '#2F3338', tailTip: '#2F3338', noMouth: true,
  mid: (g) => <Stripes g={g} color="#2F3338" n={8} w={5.5} />,
  legMark: (x, top, w) => <g fill="#2F3338"><rect x={x - w / 2} y={top + 20} width={w} height={4} /><rect x={x - w / 2} y={top + 32} width={w} height={4} /><rect x={x - w / 2} y={top + 44} width={w} height={4} /></g>,
  back: (g) => <path d={`M${g.bx + g.rx * 0.4} ${g.by - g.ry * 0.85} Q${g.hx - 8} ${g.hy - g.hr * 1.3} ${g.hx - 2} ${g.hy - g.hr} L${g.hx - 10} ${g.hy + g.hr * 0.3}Z`} fill="#2F3338" />,
  top: (g) => (
    <g stroke="#2F3338" strokeWidth={3.2} strokeLinecap="round" fill="none">
      <path d={`M${g.hx - g.hr * 0.5} ${g.hy - g.hr * 0.8} l${g.hr * 0.25} ${g.hr * 0.45} M${g.hx - g.hr * 0.05} ${g.hy - g.hr * 0.95} l${g.hr * 0.2} ${g.hr * 0.5} M${g.hx - g.hr * 0.8} ${g.hy - g.hr * 0.2} l${g.hr * 0.4} ${g.hr * 0.3}`} />
    </g>
  ),
};
const KAMELA: Q = {
  id: 'kamela', c: '#D6A85E', belly: '#E6C48A', rx: 46, ry: 28, leg: 46, legW: 9, hoof: '#8A6A3A', hr: 17, neck: 52, hdx: 16, neckW: 1.1, sc: 1.0, ear: 'round', earC: '#D6A85E',
  snout: { len: 1.2, h: 0.95, c: '#E6C48A', nose: '#4A3A2C' }, tail: 'short', tailC: '#B98A44', bx: 80, noMouth: true,
  back: (g) => <ellipse cx={g.bx - 2} cy={g.by - g.ry - 6} rx={22} ry={22} fill="#D6A85E" />,
  top: (g) => <path d={`M${g.hx - g.hr * 0.05} ${g.hy - g.hr * 0.75} q${g.hr * 0.4} -${g.hr * 0.3} ${g.hr * 0.9} -${g.hr * 0.05}`} stroke="#B98A44" strokeWidth={4} strokeLinecap="round" fill="none" />,
};
const NOSOROG: Q = {
  id: 'nosorog', c: '#8F9CA6', belly: '#A6B1BA', rx: 56, ry: 34, leg: 20, legW: 18, hoof: '#5E6A73', hr: 25, hdx: -2, hdy: 8, ear: 'point', earC: '#7A8791', bx: 84,
  snout: { len: 1.3, h: 0.95, c: '#A6B1BA', nose: '#5E6A73' }, tail: 'short', tailC: '#7A8791', noMouth: true,
  top: (g) => <path d={`M${g.hx + g.hr * 1.0} ${g.hy + g.hr * 0.05} L${g.hx + g.hr * 1.5} ${g.hy - g.hr * 0.95} L${g.hx + g.hr * 1.45} ${g.hy + g.hr * 0.25}Z`} fill="#EBDCB8" />,
};
const SLON: Q = {
  id: 'slon', c: '#A3B1BC', belly: '#B6C2CC', rx: 54, ry: 38, leg: 22, legW: 20, hoof: '#E8E0D0', hr: 30, hdx: -4, hdy: 6, ear: 'none', bx: 80, snout: null, tail: 'tuft', tailC: '#8896A2', tailTip: '#6E7C88',
  top: (g) => (
    <g>
      <path d={`M${g.hx + g.hr * 0.55} ${g.hy + g.hr * 0.05} q${g.hr * 0.55} ${g.hr * 0.2} ${g.hr * 0.5} ${g.hr * 0.95} q-2 ${g.hr * 0.6} ${-g.hr * 0.5} ${g.hr * 0.5}`} fill="none" stroke={g.c} strokeWidth={g.hr * 0.56} strokeLinecap="round" />
      <path d={`M${g.hx + g.hr * 0.4} ${g.hy + g.hr * 0.55} q${g.hr * 0.4} ${g.hr * 0.5} ${g.hr * 0.9} ${g.hr * 0.1}`} fill="none" stroke="#F7F1E3" strokeWidth={5} strokeLinecap="round" />
      <ellipse cx={g.hx - g.hr * 0.45} cy={g.hy + g.hr * 0.05} rx={g.hr * 0.62} ry={g.hr * 0.85} fill="#8E9DA9" />
      <ellipse cx={g.hx - g.hr * 0.45} cy={g.hy + g.hr * 0.05} rx={g.hr * 0.4} ry={g.hr * 0.62} fill="#C9A9AE" opacity={0.7} />
      <Eye x={g.hx + g.hr * 0.3} y={g.hy - g.hr * 0.2} r={4.2} />
    </g>
  ),
};
const ZIRAFA: Q = {
  id: 'ziraf', c: '#F3C65C', belly: '#F8DC96', rx: 38, ry: 24, leg: 52, legW: 7.5, hoof: '#6B4A28', hr: 15, neck: 54, hdx: 12, neckW: 1.1, sc: 1.0, ear: 'point', earC: '#E3A93E',
  snout: { len: 1.2, h: 0.9, c: '#F8DC96', nose: '#4A3A2C' }, tail: 'tuft', tailC: '#E3A93E', tailTip: '#6B4A28', bx: 78, noMouth: true,
  mid: (g) => <Spots pts={[[g.bx - 16, g.by - 8, 8], [g.bx + 8, g.by + 3, 8], [g.bx + 20, g.by - 10, 6], [g.bx - 28, g.by + 9, 6]]} color="#B8742F" />,
  top: (g) => {
    const pts: [number, number, number][] = [];
    for (let i = 1; i < 6; i++) {
      const t = i / 6;
      pts.push([g.bx + g.rx * 0.5 + (g.hx - g.hr * 0.1 - (g.bx + g.rx * 0.5)) * t + (i % 2 ? 4 : -4), g.by - g.ry * 0.2 + (g.hy + g.hr * 0.3 - (g.by - g.ry * 0.2)) * t, 5.4]);
    }
    return (
      <g>
        <Spots pts={pts} color="#B8742F" />
        <path d={`M${g.hx - 3} ${g.hy - g.hr * 0.9} l-2 -10 M${g.hx + 7} ${g.hy - g.hr * 0.9} l3 -10`} stroke="#B8742F" strokeWidth={3} strokeLinecap="round" />
        <circle cx={g.hx - 5} cy={g.hy - g.hr * 0.9 - 11} r={3} fill="#6B4A28" />
        <circle cx={g.hx + 10} cy={g.hy - g.hr * 0.9 - 11} r={3} fill="#6B4A28" />
      </g>
    );
  },
};

const KOZA: Q = {
  id: 'koza', c: '#F1EBDD', belly: '#E4DAC4', rx: 44, ry: 26, leg: 36, legW: 8, legC: '#E4DAC4', hoof: '#5A4A38', hr: 20, neck: 6, ear: 'floppy', earC: '#CFC2A8',
  snout: { len: 0.9, h: 0.85, c: '#E4DAC4', nose: '#4A423C' }, tail: 'short', tailC: '#F1EBDD', noMouth: true,
  top: (g) => (
    <g fill="none" strokeLinecap="round">
      <path d={`M${g.hx - 2} ${g.hy - g.hr * 0.85} q-10 -20 -22 -14 M${g.hx + 8} ${g.hy - g.hr * 0.85} q-6 -24 -22 -20`} stroke="#B49E80" strokeWidth={6} />
      <path d={`M${g.hx + g.hr * 0.5} ${g.hy + g.hr * 0.7} l-2 ${g.hr * 0.6}`} stroke="#E4DAC4" strokeWidth={6} />
    </g>
  ),
};

// ---------- mladiči ----------
const baby = (o: Q, extra: Partial<Q> = {}): Q => ({ ...o, sc: 1.4, neckW: undefined, rx: Math.round((o.rx ?? 46) * 0.62), ry: Math.round((o.ry ?? 28) * 0.74), leg: Math.round((o.leg ?? 30) * 0.55), legW: Math.max(8, Math.round((o.legW ?? 10) * 0.9)), hr: Math.round((o.hr ?? 24) * 1.28), hdy: 8, bx: 82, ...extra });
const KUZEK: Q = baby({ ...PES, id: 'kuzek', mid: (g) => <Spots pts={[[g.bx - 4, g.by - 8, 9]]} color="#B77D45" /> }, { tail: 'short' });
const TELICEK: Q = baby({ ...KRAVA, id: 'telicek', top: (g) => (
  <g>
    <ellipse cx={g.hx - g.hr * 0.55} cy={g.hy - g.hr * 0.25} rx={g.hr * 0.36} ry={g.hr * 0.2} fill="#3F3A36" transform={`rotate(-20 ${g.hx - g.hr * 0.55} ${g.hy - g.hr * 0.25})`} />
    <ellipse cx={g.hx - g.hr * 0.5} cy={g.hy - g.hr * 0.6} rx={g.hr * 0.3} ry={g.hr * 0.22} fill="#3F3A36" />
    <ellipse cx={g.hx - g.hr * 0.95} cy={g.hy - g.hr * 0.2} rx={g.hr * 0.28} ry={g.hr * 0.16} fill="#3F3A36" />
    <Eye x={g.hx + g.hr * 0.3} y={g.hy - g.hr * 0.12} r={4.2} />
  </g>
), under: undefined }, { ear: 'none' });
const ZREBICEK: Q = baby({ ...KONJ, id: 'zrebicek', neck: 0, leg: 48, hdx: 0, hdy: 10 }, { sc: 1.12, leg: 44, rx: 34, ry: 22, hr: 24, neck: 6, snout: { len: 1.35, h: 0.95, c: '#C98A52', nose: '#3B2A24' }, back: undefined, top: (g) => <path d={`M${g.hx - 2} ${g.hy - g.hr * 0.9} q-6 -10 2 -14 q8 -2 8 8`} fill="#3B2A24" stroke="#3B2A24" strokeWidth={4} strokeLinecap="round" /> });
const MUCEK: Q = baby({ ...MACKA, id: 'mucek' }, { tail: 'long' });
const JAGENJCEK: Q = baby({ ...OVCA, id: 'jagenjcek' }, { fluffy: true, rx: 30, ry: 22, leg: 20 });
const PUJSEK: Q = baby({ ...PRASIC, id: 'pujsek' }, { leg: 12, rx: 32, ry: 24, hr: 28 });
const KOZLICEK: Q = baby({ ...OVCA, id: 'kozlicek', c: '#F4EDE0', fluffy: false, belly: '#E8DECB', ear: 'floppy', earC: '#E8DECB', legC: '#B49E80', hoof: '#6B5A44', snout: { len: 0.8, h: 0.85, c: '#E8DECB', nose: '#4A423C' }, top: (g) => <path d={`M${g.hx - 2} ${g.hy - g.hr * 0.85} q-4 -12 0 -16 M${g.hx + 9} ${g.hy - g.hr * 0.85} q4 -12 8 -12`} fill="none" stroke="#B49E80" strokeWidth={4.5} strokeLinecap="round" /> });

// ---------- gozd ----------
function Mis(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={46} />
      <path d="M52 154 C 20 150 18 120 40 116" fill="none" stroke="#F2A9A0" strokeWidth={5} strokeLinecap="round" />
      <ellipse cx={96} cy={140} rx={50} ry={32} fill="#A7AEB5" />
      <ellipse cx={100} cy={152} rx={34} ry={20} fill="#E8E6E0" />
      <ellipse cx={80} cy={170} rx={11} ry={6} fill="#F2A9A0" />
      <ellipse cx={116} cy={170} rx={11} ry={6} fill="#F2A9A0" />
      <circle cx={136} cy={112} r={26} fill="#A7AEB5" />
      <circle cx={118} cy={90} r={18} fill="#A7AEB5" /><circle cx={118} cy={90} r={11} fill="#F2B3AA" />
      <circle cx={150} cy={90} r={15} fill="#8F979E" /><circle cx={150} cy={90} r={9} fill="#F2B3AA" />
      <ellipse cx={152} cy={122} rx={14} ry={10} fill="#E8E6E0" />
      <circle cx={165} cy={118} r={4.4} fill="#E58E88" />
      <Eye x={141} y={106} r={4.4} />
      <path d="M156 126 q8 -2 14 -8 M156 128 q10 2 16 -2" stroke={INK} strokeWidth={1.3} opacity={0.6} fill="none" />
    </g>
  );
}
function Veverica(): ReactNode {
  return (
    <g>
      <Shadow cx={96} rx={44} />
      <path d="M62 170 C 20 170 12 96 44 66 C 62 48 80 58 72 76 C 60 100 80 130 74 156Z" fill="#C9772F" />
      <path d="M50 70 C 40 90 44 120 58 140" fill="none" stroke="#E8A262" strokeWidth={6} strokeLinecap="round" />
      <ellipse cx={100} cy={132} rx={32} ry={40} fill="#C9772F" />
      <ellipse cx={108} cy={140} rx={19} ry={28} fill="#F6E1BE" />
      <ellipse cx={116} cy={170} rx={22} ry={7} fill="#B3631F" />
      <ellipse cx={86} cy={170} rx={14} ry={6} fill="#B3631F" />
      <circle cx={118} cy={88} r={24} fill="#C9772F" />
      <path d="M104 70 L102 46 L120 64Z" fill="#B3631F" /><path d="M126 66 L134 44 L140 70Z" fill="#B3631F" />
      <ellipse cx={132} cy={98} rx={13} ry={10} fill="#F6E1BE" />
      <circle cx={142} cy={94} r={4} fill={INK} />
      <Eye x={124} y={82} r={4.6} />
      <ellipse cx={128} cy={122} rx={9} ry={8} fill="#8A5A2E" /><circle cx={130} cy={124} r={4} fill="#6B4A28" />
      <path d="M133 126 q8 -4 6 -12" stroke="#8A5A2E" strokeWidth={5} strokeLinecap="round" fill="none" />
      <ellipse cx={140} cy={113} rx={9} ry={7} fill="#6B4A28" />
    </g>
  );
}
function Krt(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={60} />
      <path d="M20 172 Q100 136 180 172Z" fill="#8A6A4A" />
      <path d="M44 172 Q100 150 156 172Z" fill="#755838" />
      <ellipse cx={100} cy={128} rx={46} ry={34} fill="#4C5560" />
      <ellipse cx={70} cy={96} rx={0} ry={0} />
      <circle cx={136} cy={114} r={22} fill="#4C5560" />
      <path d="M146 112 L176 118 L148 126Z" fill="#F2A9A0" />
      <circle cx={176} cy={118} r={5} fill="#E58E88" />
      <Eye x={141} y={108} r={3} color="#1F2326" />
      <ellipse cx={120} cy={150} rx={20} ry={11} fill="#F2B3AA" transform="rotate(-12 120 150)" />
      <path d="M104 148 l10 -4 M108 154 l12 -3 M112 160 l12 -2" stroke="#E58E88" strokeWidth={2.4} strokeLinecap="round" />
      <ellipse cx={72} cy={160} rx={16} ry={9} fill="#F2B3AA" />
      <path d="M50 124 q-14 4 -12 18" stroke="#F2B3AA" strokeWidth={5} strokeLinecap="round" fill="none" />
    </g>
  );
}
function Zajec(): ReactNode {
  return (
    <g>
      <Shadow cx={96} rx={46} />
      <circle cx={52} cy={140} r={11} fill="#FFF8EC" />
      <ellipse cx={92} cy={132} rx={42} ry={40} fill="#C7AE96" />
      <ellipse cx={104} cy={146} rx={26} ry={26} fill="#EFE3D3" />
      <ellipse cx={78} cy={164} rx={26} ry={9} fill="#B8997B" />
      <ellipse cx={126} cy={168} rx={18} ry={6.5} fill="#B8997B" />
      <circle cx={120} cy={88} r={24} fill="#C7AE96" />
      <ellipse cx={108} cy={36} rx={9} ry={32} transform="rotate(-10 108 60)" fill="#C7AE96" /><ellipse cx={108} cy={36} rx={4.4} ry={24} transform="rotate(-10 108 60)" fill="#F2B3AA" />
      <ellipse cx={132} cy={38} rx={9} ry={32} transform="rotate(10 132 60)" fill="#B8997B" /><ellipse cx={132} cy={38} rx={4.4} ry={24} transform="rotate(10 132 60)" fill="#F2B3AA" />
      <ellipse cx={138} cy={98} rx={13} ry={10} fill="#EFE3D3" />
      <ellipse cx={148} cy={94} rx={4} ry={3.2} fill="#E58E88" />
      <Eye x={128} y={82} r={4.6} />
      <Blush x={124} y={98} r={4} />
    </g>
  );
}
function Opica(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      <path d="M62 168 C 24 170 14 124 40 112 C 52 106 60 116 52 124" fill="none" stroke="#8A5A32" strokeWidth={9} strokeLinecap="round" />
      <ellipse cx={100} cy={140} rx={38} ry={34} fill="#A06A3A" />
      <ellipse cx={104} cy={148} rx={22} ry={22} fill="#EAC9A0" />
      <ellipse cx={80} cy={170} rx={17} ry={7} fill="#8A5A32" /><ellipse cx={124} cy={170} rx={17} ry={7} fill="#8A5A32" />
      <circle cx={68} cy={88} r={13} fill="#A06A3A" /><circle cx={68} cy={88} r={7.5} fill="#EAC9A0" />
      <circle cx={134} cy={88} r={13} fill="#A06A3A" /><circle cx={134} cy={88} r={7.5} fill="#EAC9A0" />
      <circle cx={101} cy={92} r={32} fill="#A06A3A" />
      <path d="M78 86 Q101 66 124 86 Q122 112 101 116 Q80 112 78 86Z" fill="#EAC9A0" />
      <Eye x={90} y={92} r={4.4} /><Eye x={112} y={92} r={4.4} />
      <ellipse cx={101} cy={106} rx={12} ry={9} fill="#F4DDBB" />
      <circle cx={97} cy={105} r={1.6} fill="#8A5A32" /><circle cx={105} cy={105} r={1.6} fill="#8A5A32" />
      <path d="M94 111 Q101 117 108 111" fill="none" stroke="#8A5A32" strokeWidth={2.2} strokeLinecap="round" />
    </g>
  );
}
function Panda(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      <ellipse cx={100} cy={142} rx={44} ry={36} fill="#FBFAF6" />
      <ellipse cx={100} cy={168} rx={0} ry={0} />
      <ellipse cx={74} cy={170} rx={20} ry={9} fill="#2F3338" /><ellipse cx={126} cy={170} rx={20} ry={9} fill="#2F3338" />
      <path d="M58 118 Q44 144 56 164 Q70 160 74 142Z" fill="#2F3338" /><path d="M142 118 Q156 144 144 164 Q130 160 126 142Z" fill="#2F3338" />
      <circle cx={64} cy={64} r={15} fill="#2F3338" /><circle cx={136} cy={64} r={15} fill="#2F3338" />
      <circle cx={100} cy={88} r={38} fill="#FBFAF6" />
      <ellipse cx={80} cy={86} rx={11} ry={15} fill="#2F3338" transform="rotate(-24 80 86)" />
      <ellipse cx={120} cy={86} rx={11} ry={15} fill="#2F3338" transform="rotate(24 120 86)" />
      <Eye x={82} y={85} r={4} color="#1F2326" /><circle cx={83.4} cy={83.8} r={1.6} fill="#fff" />
      <Eye x={118} y={85} r={4} color="#1F2326" />
      <ellipse cx={100} cy={102} rx={7} ry={5} fill="#2F3338" />
      <path d="M92 109 Q100 117 108 109" fill="none" stroke="#2F3338" strokeWidth={2.6} strokeLinecap="round" />
      <rect x={134} y={112} width={8} height={50} rx={4} fill="#7BB86A" transform="rotate(12 138 137)" />
      <path d="M133 130 l9 -2 M135 146 l9 -2" stroke="#4F9D69" strokeWidth={3} strokeLinecap="round" transform="rotate(12 138 137)" />
    </g>
  );
}
function Kenguru(): ReactNode {
  return (
    <g>
      <Shadow cx={96} rx={54} />
      <path d="M62 160 C 36 168 22 166 12 160" fill="none" stroke="#C48A52" strokeWidth={14} strokeLinecap="round" />
      <path d="M70 168 L120 168 L124 176 L62 176Z" fill="#8A5A32" opacity={0} />
      <ellipse cx={92} cy={130} rx={34} ry={44} fill="#C98F56" transform="rotate(-8 92 130)" />
      <ellipse cx={96} cy={142} rx={20} ry={26} fill="#F0D7B4" />
      <path d="M86 150 q10 8 20 0" fill="none" stroke="#B3763F" strokeWidth={3} strokeLinecap="round" />
      <ellipse cx={92} cy={166} rx={30} ry={11} fill="#B3763F" />
      <ellipse cx={112} cy={174} rx={26} ry={5.5} fill="#8A5A32" />
      <path d="M106 124 Q122 124 124 142" fill="none" stroke="#C98F56" strokeWidth={9} strokeLinecap="round" />
      <ellipse cx={116} cy={74} rx={20} ry={22} fill="#C98F56" />
      <ellipse cx={100} cy={40} rx={7} ry={20} transform="rotate(-14 100 56)" fill="#C98F56" /><ellipse cx={100} cy={42} rx={3.4} ry={14} transform="rotate(-14 100 56)" fill="#F2B3AA" />
      <ellipse cx={126} cy={38} rx={7} ry={20} transform="rotate(10 126 56)" fill="#B3763F" /><ellipse cx={126} cy={40} rx={3.4} ry={14} transform="rotate(10 126 56)" fill="#F2B3AA" />
      <ellipse cx={132} cy={86} rx={14} ry={10} fill="#F0D7B4" /><ellipse cx={143} cy={84} rx={4} ry={3.2} fill="#3B2A24" />
      <Eye x={122} y={70} r={4.2} />
    </g>
  );
}

export const MAMMALS: Record<string, () => ReactNode> = {
  koza: q(KOZA), pes: q(PES), macka: q(MACKA), krava: q(KRAVA), ovca: q(OVCA), konj: q(KONJ), prasic: q(PRASIC), lisica: q(LISICA), srna: q(SRNA), jelen: q(JELEN),
  medved: q(MEDVED), polar: q(POLAR), jazbec: q(JAZBEC), lev: q(LEV), tiger: q(TIGER), puma: q(PUMA), gepard: q(GEPARD), zebra: q(ZEBRA), kamela: q(KAMELA),
  nosorog: q(NOSOROG), slon: q(SLON), ziraf: q(ZIRAFA),
  kuzek: q(KUZEK), telicek: q(TELICEK), zrebicek: q(ZREBICEK), mucek: q(MUCEK), jagenjcek: q(JAGENJCEK), pujsek: q(PUJSEK), kozlicek: q(KOZLICEK),
  mis: Mis, veverica: Veverica, krt: Krt, zajec: Zajec, opica: Opica, panda: Panda, kenguru: Kenguru,
};
export { G };
export type { Geo };
