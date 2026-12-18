import type { ReactNode } from 'react';
import { Blush, Shadow, shade, spikePath, INK } from './parts';

/** Osem prijaznih pošasti za igro SPOMIN (ploski slog, pogled spredaj, 200 × 200, tla pri y = 178).
 *  Vsaka ima svojo barvo, obliko telesa in obraz, da jih otrok loči že po silhueti. Brez imen na sliki. */

const W = '#fff';
const MOUTH = '#8E2F45';
const TONGUE = '#F4978E';

/** Oko: belo zrklo, barvna šarenica, zenica in sij. `look` premakne pogled (v enotah polmera). */
function Ball({ x, y, r, look = 0, iris = INK }: { x: number; y: number; r: number; look?: number; iris?: string }) {
  const px = x + look * r * 0.28;
  return (
    <g>
      <circle cx={x} cy={y} r={r} fill={W} />
      <circle cx={px} cy={y + r * 0.04} r={r * 0.62} fill={iris} />
      {iris !== INK && <circle cx={px} cy={y + r * 0.04} r={r * 0.32} fill={INK} />}
      <circle cx={px + r * 0.22} cy={y - r * 0.24} r={r * 0.2} fill={W} />
    </g>
  );
}

const Feet = ({ c, y = 176, dx = 28, rx = 21 }: { c: string; y?: number; dx?: number; rx?: number }) => (
  <g fill={shade(c, -0.22)}><ellipse cx={100 - dx} cy={y} rx={rx} ry={10} /><ellipse cx={100 + dx} cy={y} rx={rx} ry={10} /></g>
);
const Arm = ({ c, x, y, flip = 1, rot = 22 }: { c: string; x: number; y: number; flip?: 1 | -1; rot?: number }) => (
  <ellipse cx={x} cy={y} rx={11} ry={20} fill={shade(c, -0.1)} transform={`rotate(${rot * flip} ${x} ${y})`} />
);

/** Zelena enooka pošast z rumenima rogovoma in odprtimi usti. */
function Zelena() {
  const c = '#5FBF6E';
  return (
    <g>
      <Shadow cx={100} cy={180} rx={62} />
      <path d="M64 64 C 54 46 56 32 66 22 C 74 34 80 46 86 58Z" fill="#FFD166" />
      <path d="M136 64 C 146 46 144 32 134 22 C 126 34 120 46 114 58Z" fill="#FFD166" />
      <Feet c={c} y={176} dx={30} />
      <Arm c={c} x={38} y={124} />
      <Arm c={c} x={162} y={124} flip={-1} />
      <ellipse cx={100} cy={114} rx={62} ry={64} fill={c} />
      <ellipse cx={100} cy={140} rx={38} ry={32} fill={shade(c, 0.35)} />
      <circle cx={100} cy={92} r={29} fill={W} />
      <circle cx={104} cy={94} r={17} fill="#3A7BD5" />
      <circle cx={104} cy={94} r={9} fill={INK} />
      <circle cx={110} cy={88} r={4.6} fill={W} />
      <path d="M74 128 Q100 168 126 128Z" fill={MOUTH} />
      <path d="M82 129 l7 11 l7 -10Z" fill={W} />
      <path d="M104 130 l7 10 l7 -11Z" fill={W} />
      <ellipse cx={100} cy={148} rx={11} ry={5} fill={TONGUE} />
    </g>
  );
}

/** Vijolična pošast z očesoma na pecljih. */
function Vijola() {
  const c = '#9B6FD8';
  const stalk = shade(c, -0.18);
  return (
    <g>
      <Shadow cx={100} cy={180} rx={56} />
      <path d="M82 72 Q68 52 64 40" fill="none" stroke={stalk} strokeWidth={8} strokeLinecap="round" />
      <path d="M118 72 Q132 52 136 40" fill="none" stroke={stalk} strokeWidth={8} strokeLinecap="round" />
      <Feet c={c} y={177} dx={26} rx={19} />
      <path d="M54 124 Q30 118 28 142" fill="none" stroke={stalk} strokeWidth={11} strokeLinecap="round" />
      <path d="M146 124 Q170 118 172 142" fill="none" stroke={stalk} strokeWidth={11} strokeLinecap="round" />
      <circle cx={28} cy={146} r={9} fill={stalk} /><circle cx={172} cy={146} r={9} fill={stalk} />
      <ellipse cx={100} cy={118} rx={50} ry={60} fill={c} />
      <ellipse cx={100} cy={142} rx={30} ry={30} fill={shade(c, 0.32)} />
      <g fill={shade(c, 0.22)}><circle cx={76} cy={88} r={6} /><circle cx={126} cy={84} r={5} /><circle cx={112} cy={102} r={4} /></g>
      <Ball x={62} y={34} r={17} look={1} iris="#F29E4C" />
      <Ball x={138} y={34} r={17} look={-1} iris="#F29E4C" />
      <path d="M76 118 Q100 148 124 118Z" fill={MOUTH} />
      <ellipse cx={100} cy={128} rx={10} ry={5} fill={TONGUE} />
      <Blush x={68} y={120} r={6} /><Blush x={132} y={120} r={6} />
    </g>
  );
}

/** Oranžna kosmata kepa z velikim nasmeškom in zobmi. */
function Dlaka() {
  const c = '#F29E4C';
  return (
    <g>
      <Shadow cx={100} cy={180} rx={60} />
      <Feet c={c} y={177} dx={26} rx={20} />
      <polygon points={spikePath(100, 108, 78, 18, 12, 0, 2 * Math.PI)} fill={shade(c, -0.12)} />
      <circle cx={100} cy={108} r={66} fill={c} />
      <circle cx={64} cy={52} r={11} fill={shade(c, -0.12)} /><circle cx={136} cy={52} r={11} fill={shade(c, -0.12)} />
      <circle cx={64} cy={52} r={5.5} fill="#F4A89A" /><circle cx={136} cy={52} r={5.5} fill="#F4A89A" />
      <Ball x={78} y={92} r={16} look={1} />
      <Ball x={122} y={92} r={16} look={-1} />
      <path d="M94 110 h12 l-6 8Z" fill="#7A3B2E" />
      <path d="M64 124 Q100 168 136 124Z" fill={MOUTH} />
      <g fill={W}>{[0, 1, 2, 3].map((i) => <rect key={i} x={74 + i * 14} y={124} width={11} height={13} rx={3} />)}</g>
      <ellipse cx={100} cy={148} rx={12} ry={5} fill={TONGUE} />
      <Blush x={56} y={112} r={6} /><Blush x={144} y={112} r={6} />
    </g>
  );
}

/** Modra kockasta pošast s tremi očmi, anteno in cikcakastimi zobmi. */
function Kocka() {
  const c = '#4FA3E0';
  const d = shade(c, -0.16);
  return (
    <g>
      <Shadow cx={100} cy={180} rx={60} />
      <path d="M100 52 V30" stroke={d} strokeWidth={6} strokeLinecap="round" />
      <circle cx={100} cy={24} r={10} fill="#FFD166" />
      <path d="M46 76 L28 46 L68 62Z" fill={d} /><path d="M154 76 L172 46 L132 62Z" fill={d} />
      <rect x={60} y={166} width={26} height={14} rx={7} fill={d} /><rect x={114} y={166} width={26} height={14} rx={7} fill={d} />
      <rect x={40} y={50} width={120} height={124} rx={32} fill={c} />
      <rect x={62} y={124} width={76} height={42} rx={20} fill={shade(c, 0.35)} />
      <Ball x={68} y={92} r={13} look={1} iris="#2F3E46" />
      <Ball x={100} y={82} r={16} />
      <Ball x={132} y={92} r={13} look={-1} iris="#2F3E46" />
      <path d="M68 120 Q100 156 132 120Z" fill={MOUTH} />
      <path d="M72 121 l7 11 l7 -11 l7 11 l7 -11 l7 11 l7 -11 l7 11 l7 -11Z" fill={W} />
    </g>
  );
}

/** Rdeča pošast z velikima belima rogovoma, repom s puščico in dvema podočnjakoma. */
function Rogata() {
  const c = '#E8574A';
  return (
    <g>
      <Shadow cx={100} cy={180} rx={62} />
      <path d="M58 74 C 36 60 34 32 50 12 C 56 34 70 50 88 58Z" fill="#FFF1D0" />
      <path d="M142 74 C 164 60 166 32 150 12 C 144 34 130 50 112 58Z" fill="#FFF1D0" />
      <path d="M156 152 C 184 154 190 128 178 112" fill="none" stroke={shade(c, -0.15)} strokeWidth={8} strokeLinecap="round" />
      <path d="M170 106 L188 112 L178 126Z" fill={shade(c, -0.15)} />
      <Feet c={c} y={177} dx={30} />
      <Arm c={c} x={38} y={126} />
      <Arm c={c} x={162} y={126} flip={-1} />
      <ellipse cx={100} cy={114} rx={62} ry={64} fill={c} />
      <ellipse cx={100} cy={142} rx={36} ry={32} fill="#FFD9B0" />
      <g fill={shade('#FFD9B0', -0.12)}><circle cx={86} cy={146} r={4} /><circle cx={106} cy={140} r={4} /><circle cx={116} cy={154} r={4} /></g>
      <path d="M64 82 L92 86" stroke={INK} strokeWidth={6} strokeLinecap="round" />
      <path d="M136 82 L108 86" stroke={INK} strokeWidth={6} strokeLinecap="round" />
      <Ball x={78} y={102} r={15} look={1} />
      <Ball x={122} y={102} r={15} look={-1} />
      <path d="M74 124 Q100 154 126 124Z" fill={MOUTH} />
      <path d="M80 125 l7 12 l7 -11Z" fill={W} /><path d="M106 126 l7 11 l7 -12Z" fill={W} />
    </g>
  );
}

/** Rumeni duhec z valovitim spodnjim robom, pikami in iztegnjenim jezikom. */
function Duh() {
  const c = '#FFD23F';
  return (
    <g>
      <Shadow cx={100} cy={182} rx={54} />
      <ellipse cx={40} cy={120} rx={11} ry={19} fill={shade(c, -0.1)} transform="rotate(24 40 120)" />
      <ellipse cx={160} cy={120} rx={11} ry={19} fill={shade(c, -0.1)} transform="rotate(-24 160 120)" />
      <path d="M44 172 V104 C44 58 68 34 100 34 C132 34 156 58 156 104 V172 q-14 14 -28 0 q-14 -14 -28 0 q-14 14 -28 0 q-14 -14 -28 0Z" fill={c} />
      <g fill="#FFA726"><circle cx={72} cy={66} r={8} /><circle cx={132} cy={62} r={7} /><circle cx={58} cy={126} r={7} /><circle cx={146} cy={134} r={8} /><circle cx={104} cy={56} r={4.5} /></g>
      <Ball x={80} y={96} r={17} look={1} />
      <Ball x={120} y={96} r={17} look={-1} />
      <path d="M80 126 Q98 142 116 126" fill="none" stroke={MOUTH} strokeWidth={6} strokeLinecap="round" />
      <path d="M102 134 q0 20 12 18 q11 -2 7 -20Z" fill={TONGUE} />
      <Blush x={62} y={118} r={6} /><Blush x={138} y={118} r={6} />
    </g>
  );
}

/** Roza pošast s štirimi lovkami, enim velikim očesom in dvema majhnima na vrhu. */
function Roza() {
  const c = '#F08CB8';
  const d = shade(c, -0.14);
  return (
    <g>
      <Shadow cx={100} cy={182} rx={58} />
      {[60, 84, 116, 140].map((x, i) => (
        <path key={x} d={`M${x} 140 C ${x + (i % 2 ? 16 : -16)} 154 ${x + (i % 2 ? -16 : 16)} 166 ${x} 180`} fill="none" stroke={d} strokeWidth={15} strokeLinecap="round" />
      ))}
      <circle cx={100} cy={96} r={60} fill={c} />
      <g fill={shade(c, 0.38)}><circle cx={64} cy={64} r={7} /><circle cx={140} cy={58} r={6} /><circle cx={150} cy={96} r={5} /><circle cx={52} cy={104} r={5} /></g>
      <path d="M84 52 Q80 36 74 28" fill="none" stroke={d} strokeWidth={6} strokeLinecap="round" />
      <path d="M116 52 Q120 36 126 28" fill="none" stroke={d} strokeWidth={6} strokeLinecap="round" />
      <Ball x={72} y={26} r={10} look={1} />
      <Ball x={128} y={26} r={10} look={-1} />
      <Ball x={100} y={92} r={25} iris="#7A52C7" />
      <ellipse cx={100} cy={134} rx={9} ry={8} fill={MOUTH} />
      <Blush x={66} y={120} r={6} /><Blush x={134} y={120} r={6} />
    </g>
  );
}

/** Turkizen zmajček z oranžnimi bodicami na hrbtu, repom in širokim smehljajem. */
function Dino() {
  const c = '#3FBFB0';
  const sp = '#F29E4C';
  return (
    <g>
      <Shadow cx={100} cy={180} rx={62} />
      <path d="M150 152 C 178 160 194 142 186 118 C 180 138 166 142 146 134Z" fill={shade(c, -0.14)} />
      <path d="M68 56 L78 24 L94 52Z" fill={sp} /><path d="M90 48 L100 14 L110 48Z" fill={sp} /><path d="M106 52 L122 24 L132 56Z" fill={sp} />
      <Feet c={c} y={177} dx={30} />
      <Arm c={c} x={40} y={128} />
      <Arm c={c} x={160} y={128} flip={-1} />
      <ellipse cx={100} cy={114} rx={60} ry={64} fill={c} />
      <ellipse cx={100} cy={146} rx={38} ry={28} fill={shade(c, 0.4)} />
      <ellipse cx={100} cy={118} rx={32} ry={22} fill={shade(c, 0.22)} />
      <ellipse cx={90} cy={112} rx={3.6} ry={4.4} fill={INK} /><ellipse cx={110} cy={112} rx={3.6} ry={4.4} fill={INK} />
      <Ball x={72} y={88} r={14} look={1} />
      <Ball x={128} y={88} r={14} look={-1} />
      <path d="M80 128 Q100 146 120 128" fill="none" stroke={MOUTH} strokeWidth={6} strokeLinecap="round" />
      <Blush x={58} y={112} r={6} /><Blush x={142} y={112} r={6} />
    </g>
  );
}

export const MONSTERS: Record<string, () => ReactNode> = {
  zelena: Zelena, vijola: Vijola, dlaka: Dlaka, kocka: Kocka, rogata: Rogata, duh: Duh, roza: Roza, dino: Dino,
};
export const MONSTER_IDS = Object.keys(MONSTERS);
