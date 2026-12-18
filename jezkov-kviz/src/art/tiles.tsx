import type { ReactNode } from 'react';
import { ANIMALS } from './index';
import { Svg, INK, spikePath } from './parts';
import { MONSTERS } from './posasti';

const at = (id: string, x: number, y: number, s: number) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>{ANIMALS[id]?.()}</g>
);
const mon = (id: string, x: number, y: number, s: number) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>{MONSTERS[id]?.()}</g>
);
const Disc = ({ c, r = 78, o = 0.35 }: { c: string; r?: number; o?: number }) => <circle cx={100} cy={104} r={r} fill={c} opacity={o} />;
const Digit = ({ x, y, ch, bg }: { x: number; y: number; ch: string; bg: string }) => (
  <g>
    <rect x={x} y={y} width={52} height={60} rx={12} fill={bg} />
    <rect x={x} y={y + 50} width={52} height={10} rx={5} fill="#000" opacity={0.12} />
    <text x={x + 26} y={y + 46} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={42} fill="#fff">{ch}</text>
  </g>
);

const TILES: Record<string, () => ReactNode> = {
  posasti: () => (<g><Disc c="#fff" />{mon('dlaka', 66, 40, 0.66)}{mon('zelena', -12, 50, 0.8)}</g>),
  zivali: () => (<g><Disc c="#fff" />{at('zajec', -6, 38, 0.52)}{at('piscancek', 118, 48, 0.46)}{at('lisica', 10, 6, 1.0)}</g>),
  junaki: () => (
    <g>
      <Disc c="#fff" />
      <path d="M40 58 C 70 40 130 40 160 58 L184 176 C 132 152 68 152 16 176Z" fill="#E0594A" />
      <path d="M40 58 C 70 46 130 46 160 58 L168 100 C 130 84 70 84 32 100Z" fill="#C94A3F" opacity={0.55} />
      <path d="M62 66 L138 66 L138 116 C 138 142 108 158 100 162 C 92 158 62 142 62 116Z" fill="#FFD166" />
      <path d="M72 74 L128 74 L128 114 C 128 134 106 148 100 152 C 94 148 72 134 72 114Z" fill="#5BA8D9" />
      <path d="M108 80 L84 114 L98 114 L90 142 L118 104 L103 104Z" fill="#FFD166" />
      <path d="M58 34 C 78 22 122 22 142 34 C 142 52 128 62 114 56 C 106 52 94 52 86 56 C 72 62 58 52 58 34Z" fill="#2F3E46" />
      <ellipse cx={80} cy={40} rx={9} ry={5.4} fill="#fff" /><ellipse cx={120} cy={40} rx={9} ry={5.4} fill="#fff" />
    </g>
  ),
  narava: () => (
    <g>
      <Disc c="#fff" />
      <circle cx={150} cy={52} r={24} fill="#FFD166" />
      <g stroke="#FFD166" strokeWidth={5} strokeLinecap="round">{[0, 45, 90, 135, 180, 225, 270, 315].map((a) => <path key={a} d="M150 14 L150 20" transform={`rotate(${a} 150 52)`} />)}</g>
      <path d="M40 92 C 24 92 22 70 42 68 C 44 50 74 48 80 66 C 98 62 108 84 92 92Z" fill="#E4EEF4" />
      <path d="M50 100 l-4 12 M66 100 l-4 12 M82 100 l-4 12" stroke="#5BA8D9" strokeWidth={5} strokeLinecap="round" />
      <rect x={90} y={120} width={14} height={50} rx={5} fill="#8A5A32" />
      <circle cx={96} cy={104} r={32} fill="#4F9D69" /><circle cx={76} cy={120} r={22} fill="#6DBE62" /><circle cx={118} cy={122} r={22} fill="#3F8F5A" />
      <circle cx={52} cy={164} r={8} fill="#F2706A" /><circle cx={52} cy={164} r={3} fill="#FFD166" /><path d="M52 172 L52 184" stroke="#4F9D69" strokeWidth={3} />
      <circle cx={150} cy={170} r={8} fill="#F29E4C" /><circle cx={150} cy={170} r={3} fill="#FFD166" /><path d="M150 178 L150 188" stroke="#4F9D69" strokeWidth={3} />
    </g>
  ),
  stevila: () => (<g><Disc c="#fff" /><Digit x={22} y={90} ch="1" bg="#F29E4C" /><Digit x={74} y={58} ch="2" bg="#5BA8D9" /><Digit x={126} y={90} ch="3" bg="#4F9D69" /><circle cx={100} cy={30} r={0} /><g fill="#FFD166"><circle cx={48} cy={50} r={7} /><circle cx={160} cy={58} r={6} /><circle cx={100} cy={172} r={7} /></g></g>),
  barve: () => (
    <g>
      <Disc c="#fff" />
      <circle cx={72} cy={84} r={40} fill="#E8776F" />
      <rect x={96} y={60} width={78} height={78} rx={10} fill="#5BA8D9" opacity={0.92} />
      <path d="M100 176 L40 108 L160 108Z" fill="#FFD166" opacity={0.95} />
    </g>
  ),
  telo: () => (
    <g>
      <Disc c="#fff" />
      <path d="M20 86 C 52 40 148 40 180 86 C 148 132 52 132 20 86Z" fill="#fff" />
      <circle cx={100} cy={86} r={34} fill="#5BA8D9" /><circle cx={100} cy={86} r={17} fill={INK} /><circle cx={110} cy={76} r={7} fill="#fff" />
      <path d="M100 178 C 64 150 56 128 76 118 C 90 112 98 122 100 128 C 102 122 110 112 124 118 C 144 128 136 150 100 178Z" fill="#E0594A" />
    </g>
  ),
  promet: () => (
    <g>
      <Disc c="#fff" />
      <rect x={70} y={22} width={60} height={134} rx={18} fill="#3C4A52" />
      <circle cx={100} cy={52} r={16} fill="#E8574A" /><circle cx={100} cy={90} r={16} fill="#FFD166" /><circle cx={100} cy={128} r={16} fill="#5CC27A" />
      <rect x={94} y={156} width={12} height={22} fill="#3C4A52" />
      <path d="M20 184 L180 184" stroke="#3C4A52" strokeWidth={8} strokeLinecap="round" />
    </g>
  ),
  branje: () => (
    <g>
      <Disc c="#fff" />
      <Digit x={28} y={38} ch="A" bg="#E0689A" />
      <Digit x={74} y={70} ch="B" bg="#5BA8D9" />
      <Digit x={120} y={102} ch="C" bg="#F29E4C" />
      <path d="M30 160 H170" stroke={INK} strokeWidth={6} strokeLinecap="round" opacity={0.25} />
    </g>
  ),
  anglescina: () => (
    <g>
      <Disc c="#fff" />
      <path d="M100 26 C 150 26 178 48 178 78 C 178 108 150 128 100 128 C 94 128 88 128 82 127 L54 152 L60 122 C 38 112 22 96 22 78 C 22 48 50 26 100 26Z" fill="#E0689A" />
      <text x={100} y={92} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={54} fill="#fff">HI!</text>
      <path d="M128 140 C 160 140 182 154 182 172 C 182 186 170 196 150 198 L168 214 L144 202 C 134 202 126 200 120 197 C 108 192 104 184 104 172 C 104 154 112 140 128 140Z" fill="#FFD166" transform="translate(0 -22) scale(.96 .96) translate(4 8)" />
    </g>
  ),
  'b-crke': () => (<g><Disc c="#fff" /><Digit x={34} y={46} ch="Č" bg="#E0689A" /><Digit x={110} y={46} ch="A" bg="#5BA8D9" /><Digit x={72} y={112} ch="B" bg="#F29E4C" /></g>),
  'b-besede': () => (
    <g>
      <Disc c="#fff" />
      <rect x={52} y={26} width={96} height={86} rx={16} fill="#DDEEF8" stroke={INK} strokeWidth={5} />
      {at('pes', 46, 26, 0.52)}
      <rect x={34} y={126} width={132} height={44} rx={14} fill="#5BA8D9" />
      <text x={100} y={158} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={34} fill="#fff">PES</text>
    </g>
  ),
  'b-rime': () => (
    <g>
      <Disc c="#fff" />
      <rect x={20} y={46} width={76} height={50} rx={14} fill="#9B7EDE" />
      <rect x={104} y={104} width={76} height={50} rx={14} fill="#E0689A" />
      <text x={58} y={82} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={23} fill="#fff">ŽOGA</text>
      <text x={142} y={140} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={23} fill="#fff">NOGA</text>
      <path d="M96 74 C 130 70 136 92 142 100" fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" strokeDasharray="2 12" />
    </g>
  ),
  'b-zlogi': () => (
    <g>
      <Disc c="#fff" />
      <rect x={20} y={54} width={74} height={62} rx={14} fill="#F29E4C" />
      <rect x={106} y={54} width={74} height={62} rx={14} fill="#5BA8D9" />
      <text x={57} y={100} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={38} fill="#fff">RI</text>
      <text x={143} y={100} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={38} fill="#fff">BA</text>
      <circle cx={80} cy={146} r={9} fill={INK} /><circle cx={120} cy={146} r={9} fill={INK} />
    </g>
  ),
  'b-stavki': () => (
    <g>
      <Disc c="#fff" />
      <rect x={24} y={46} width={60} height={26} rx={9} fill="#3FA7A0" /><rect x={92} y={46} width={84} height={26} rx={9} fill="#F29E4C" />
      <rect x={24} y={86} width={92} height={26} rx={9} fill="#9B7EDE" /><rect x={124} y={86} width={52} height={26} rx={9} fill="#3FA7A0" />
      <rect x={24} y={126} width={70} height={26} rx={9} fill="#E0689A" /><circle cx={112} cy={147} r={7} fill={INK} />
    </g>
  ),
  'b-nesodi': () => (
    <g>
      <Disc c="#fff" />
      <circle cx={58} cy={80} r={30} fill="#E9B422" /><circle cx={142} cy={80} r={30} fill="#E9B422" />
      <rect x={68} y={116} width={64} height={52} rx={12} fill="#E0689A" />
      <text x={100} y={156} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={42} fill="#fff">?</text>
    </g>
  ),
  sestavi: () => (
    <g>
      <Disc c="#fff" />
      <Digit x={18} y={42} ch="P" bg="#4F9D69" /><Digit x={74} y={42} ch="E" bg="#4F9D69" />
      <rect x={134} y={42} width={52} height={60} rx={12} fill="none" stroke={INK} strokeWidth={5} strokeDasharray="8 8" opacity={0.5} />
      <Digit x={74} y={122} ch="S" bg="#F29E4C" />
      <path d="M118 130 C 134 122 146 112 156 106" fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" />
      <path d="M144 104 L158 104 L156 118" fill="none" stroke={INK} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />
    </g>
  ),
  spomin: () => (
    <g>
      <Disc c="#fff" />
      <rect x={20} y={46} width={72} height={100} rx={14} fill="#4F9D69" transform="rotate(-8 56 96)" />
      <path d="M56 70 C 74 82 78 104 56 118 C 34 104 38 82 56 70Z" fill="#fff" opacity={0.85} transform="rotate(-8 56 96)" />
      <rect x={108} y={46} width={72} height={100} rx={14} fill="#FDEBD3" stroke="#E8776F" strokeWidth={6} transform="rotate(8 144 96)" />
      <g transform="rotate(8 144 96)">{at('mis', 112, 66, 0.34)}</g>
    </g>
  ),
  'b-vse': () => (<g><Disc c="#fff" />{at('sova', -10, 14, 0.8)}<Digit x={116} y={104} ch="A" bg="#8DB63C" /><Digit x={140} y={52} ch="B" bg="#E0689A" /></g>),
  domace: () => (<g><Disc c="#fff" />{at('krava', -18, 22, 0.9)}{at('kokos', 100, 70, 0.62)}</g>),
  gozd: () => (<g><Disc c="#fff" /><path d="M150 176 L150 100 M150 100 L128 134 H172Z M150 74 L124 116 H176Z M150 46 L118 96 H182Z" fill="#3F8F5A" stroke="#3F8F5A" strokeWidth={2} strokeLinejoin="round" />{at('jez', -6, 40, 0.8)}</g>),
  divje: () => (<g><Disc c="#fff" />{at('slon', -22, 18, 0.9)}{at('kenguru', 88, 70, 0.62)}</g>),
  znalci: () => (
    <g>
      <Disc c="#fff" />
      {at('sova', -6, 10, 0.95)}
      <path d="M150 20 l6 14 l15 2 l-11 10 l3 15 l-13 -8 l-13 8 l3 -15 l-11 -10 l15 -2Z" fill="#FFD166" />
      <g transform="translate(120 112)"><circle cx={22} cy={22} r={20} fill="#CFE6F2" stroke={INK} strokeWidth={7} /><path d="M38 38 L58 58" stroke={INK} strokeWidth={9} strokeLinecap="round" /></g>
    </g>
  ),
  vse: () => (<g><Disc c="#fff" />{at('ziraf', -10, 4, 0.7)}{at('pes', 60, 78, 0.55)}{at('delfin', 100, 20, 0.5)}{at('zajec', 6, 100, 0.5)}</g>),
  morje: () => (<g><Disc c="#fff" />{at('delfin', -4, -4, 0.82)}{at('pingvin', 96, 62, 0.62)}<path d="M0 168 q25 -12 50 0 t50 0 t50 0 t50 0 V200 H0Z" fill="#fff" opacity={0.5} /></g>),
};

export function TileArt({ id }: { id: string }) {
  void spikePath;
  return <Svg>{TILES[id]?.()}</Svg>;
}
