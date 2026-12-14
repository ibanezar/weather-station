import type { ReactNode } from 'react';
import { Eye, Shadow, Blush, INK } from './parts';

const legs = (x1: number, x2: number, top: number, color = '#F29E4C', w = 4.5, toe = 9) => (
  <g stroke={color} strokeWidth={w} strokeLinecap="round" fill="none">
    <path d={`M${x1} ${top} L${x1} 168 M${x1} 168 l${toe} 3 M${x1} 168 l-3 4`} />
    <path d={`M${x2} ${top} L${x2} 168 M${x2} 168 l${toe} 3 M${x2} 168 l-3 4`} />
  </g>
);

function Kokos(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      {legs(92, 112, 140)}
      <path d="M58 100 Q34 70 40 44 Q56 60 66 86Z" fill="#A9703A" /><path d="M54 106 Q24 90 22 60 Q44 70 62 96Z" fill="#C98A4C" />
      <ellipse cx={98} cy={118} rx={46} ry={38} fill="#E9B872" />
      <ellipse cx={104} cy={134} rx={32} ry={20} fill="#F6DDB0" />
      <path d="M62 112 Q90 94 112 130 Q86 152 62 130Z" fill="#CF9550" />
      <path d="M72 116 q8 -3 14 2 M76 128 q8 -3 14 2" stroke="#B3763F" strokeWidth={2.4} fill="none" strokeLinecap="round" />
      <path d="M122 100 Q130 70 142 66 L146 100Z" fill="#E9B872" />
      <circle cx={140} cy={72} r={21} fill="#E9B872" />
      <path d="M128 54 q2 -14 10 -8 q4 -12 12 -4 q8 -6 8 8 q-4 6 -14 6Z" fill="#E0463F" />
      <path d="M156 70 L176 78 L156 86Z" fill="#F2A33A" />
      <path d="M150 88 q4 14 -2 18 q-10 -6 -4 -18Z" fill="#E0463F" />
      <Eye x={146} y={68} r={4.4} />
    </g>
  );
}
function Petelin(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      <g>
        <path d="M60 110 C 12 110 4 52 40 30 C 38 60 58 78 68 96Z" fill="#2E7D5B" />
        <path d="M62 114 C 24 124 8 90 18 62 C 30 84 52 92 66 102Z" fill="#E0463F" />
        <path d="M60 112 C 30 100 30 72 48 56 C 48 76 62 88 70 98Z" fill="#F29E4C" />
      </g>
      {legs(94, 114, 142, '#E8A33A', 5)}
      <ellipse cx={100} cy={122} rx={42} ry={36} fill="#C9552B" />
      <ellipse cx={108} cy={136} rx={28} ry={18} fill="#2F3338" />
      <path d="M70 110 Q96 92 118 126 Q92 150 70 128Z" fill="#E7B03A" />
      <path d="M118 108 Q128 66 140 56 L150 100Z" fill="#E7B03A" />
      <circle cx={140} cy={62} r={21} fill="#F3D19B" />
      <path d="M126 44 q0 -20 9 -12 q4 -16 12 -6 q9 -6 8 10 q-2 10 -14 10Z" fill="#E0463F" />
      <path d="M156 60 L178 68 L156 76Z" fill="#F2A33A" />
      <path d="M150 78 q5 16 -2 20 q-12 -8 -3 -20Z" fill="#E0463F" />
      <Eye x={146} y={58} r={4.4} />
    </g>
  );
}
function Raca(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      {legs(92, 110, 150, '#F2A33A', 5, 12)}
      <path d="M52 110 Q40 96 38 84 Q56 90 66 108Z" fill="#6E5538" />
      <ellipse cx={98} cy={124} rx={46} ry={32} fill="#B08A5E" />
      <ellipse cx={108} cy={138} rx={32} ry={16} fill="#D8C2A0" />
      <path d="M66 118 Q92 100 116 128 Q90 146 66 134Z" fill="#9A7448" />
      <path d="M86 116 Q96 112 108 124 Q96 132 86 124Z" fill="#4C7FB0" />
      <path d="M120 100 Q128 72 138 66 L146 100Z" fill="#2E7D5B" />
      <rect x={124} y={92} width={22} height={5} rx={2.5} fill="#fff" transform="rotate(-18 135 94)" />
      <circle cx={140} cy={68} r={21} fill="#2E7D5B" />
      <path d="M154 64 Q176 62 180 72 Q172 80 154 78Z" fill="#F4C242" />
      <Eye x={145} y={62} r={4.2} />
    </g>
  );
}
function Gos(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      {legs(92, 112, 146, '#F29E4C', 5.5, 13)}
      <path d="M52 112 Q36 100 30 84 Q54 92 66 108Z" fill="#E3E6E8" />
      <ellipse cx={96} cy={122} rx={46} ry={32} fill="#FAFAF7" />
      <ellipse cx={100} cy={136} rx={32} ry={16} fill="#E9ECEE" />
      <path d="M62 116 Q90 98 112 128 Q88 146 62 132Z" fill="#E3E6E8" />
      <path d="M120 108 C 134 92 112 70 126 50" fill="none" stroke="#FAFAF7" strokeWidth={17} strokeLinecap="round" />
      <circle cx={130} cy={44} r={15} fill="#FAFAF7" />
      <path d="M140 40 Q166 38 170 48 Q162 56 140 54Z" fill="#F29E4C" />
      <circle cx={142} cy={39} r={3.6} fill="#E58E3A" />
      <Eye x={133} y={40} r={3.8} />
    </g>
  );
}
function Piscancek(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={42} />
      {legs(92, 110, 150, '#F29E4C', 4, 8)}
      <circle cx={100} cy={112} r={44} fill="#FFD966" />
      <ellipse cx={100} cy={128} rx={30} ry={20} fill="#FFE9A0" />
      <path d="M96 62 q-4 -14 2 -16 M104 62 q2 -12 8 -12" stroke="#F2BE36" strokeWidth={4} strokeLinecap="round" fill="none" />
      <ellipse cx={70} cy={118} rx={14} ry={20} fill="#F6C84A" transform="rotate(14 70 118)" />
      <path d="M128 100 L152 108 L128 116Z" fill="#F2A33A" />
      <Eye x={116} y={96} r={5.4} />
      <Blush x={118} y={118} r={5} />
      <path d="M40 160 L56 150 L64 160 L74 148 L84 160 L96 152 L102 162 L110 150 L124 160 L134 150 L150 160 L156 172 L40 172Z" fill="#fff" opacity={0} />
    </g>
  );
}
function Racka(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={42} />
      {legs(90, 108, 150, '#F29E4C', 4, 12)}
      <path d="M62 110 q-16 -6 -18 -20 q16 2 28 16Z" fill="#F6C84A" />
      <ellipse cx={96} cy={122} rx={40} ry={34} fill="#FFD966" />
      <ellipse cx={100} cy={136} rx={28} ry={18} fill="#FFE9A0" />
      <ellipse cx={80} cy={122} rx={14} ry={20} fill="#F6C84A" transform="rotate(12 80 122)" />
      <circle cx={126} cy={78} r={26} fill="#FFD966" />
      <path d="M138 80 Q166 76 172 88 Q160 98 138 94Z" fill="#F29E4C" />
      <Eye x={132} y={72} r={4.8} />
      <Blush x={126} y={90} r={4.4} />
    </g>
  );
}
function Sova(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={58} />
      <rect x={30} y={150} width={140} height={13} rx={6.5} fill="#8A5A32" />
      <path d="M150 150 l14 -14 M158 152 l14 -10" stroke="#6B4A28" strokeWidth={5} strokeLinecap="round" />
      <ellipse cx={100} cy={116} rx={46} ry={48} fill="#8E6B4A" />
      <ellipse cx={100} cy={132} rx={30} ry={30} fill="#E8D4AE" />
      <path d="M84 124 q4 4 8 0 M96 124 q4 4 8 0 M108 124 q4 4 8 0 M90 138 q4 4 8 0 M102 138 q4 4 8 0" stroke="#B88B5A" strokeWidth={2.4} fill="none" strokeLinecap="round" />
      <path d="M56 100 Q42 130 62 150 Q74 126 68 104Z" fill="#6E5036" /><path d="M144 100 Q158 130 138 150 Q126 126 132 104Z" fill="#6E5036" />
      <path d="M62 56 L70 34 L86 54Z" fill="#6E5036" /><path d="M138 56 L130 34 L114 54Z" fill="#6E5036" />
      <circle cx={100} cy={76} r={38} fill="#8E6B4A" />
      <circle cx={82} cy={78} r={21} fill="#F3E6C8" /><circle cx={118} cy={78} r={21} fill="#F3E6C8" />
      <circle cx={82} cy={78} r={15} fill="#F2B33A" /><circle cx={118} cy={78} r={15} fill="#F2B33A" />
      <circle cx={82} cy={78} r={8.5} fill="#1F2326" /><circle cx={118} cy={78} r={8.5} fill="#1F2326" />
      <circle cx={85} cy={74.5} r={3} fill="#fff" /><circle cx={121} cy={74.5} r={3} fill="#fff" />
      <path d="M94 88 L100 102 L106 88Z" fill="#E58E3A" />
    </g>
  );
}
function Lastovka(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      <path d="M18 150 L190 150" stroke="#6B7A86" strokeWidth={3} />
      <path d="M26 118 L60 104 L56 124Z M30 140 L62 120 L58 130Z" fill="#1F3A73" />
      <path d="M62 112 Q96 94 142 108 Q150 128 116 136 Q82 140 62 124Z" fill="#2B4C8C" />
      <path d="M92 126 Q118 134 140 124 Q132 140 106 142Z" fill="#F4E6CC" />
      <path d="M60 110 Q30 96 8 112 Q36 110 66 122Z" fill="#1F3A73" />
      <circle cx={144} cy={108} r={17} fill="#2B4C8C" />
      <path d="M142 112 Q156 122 144 124 Q134 122 134 114Z" fill="#C9452B" />
      <path d="M156 106 L170 112 L156 116Z" fill="#2F3338" />
      <Eye x={147} y={102} r={3.6} />
      <path d="M108 148 L108 140 M120 148 L120 140" stroke="#2F3338" strokeWidth={3} strokeLinecap="round" />
    </g>
  );
}
function Zolna(): ReactNode {
  return (
    <g>
      <Shadow cx={110} rx={44} />
      <rect x={118} y={8} width={46} height={166} rx={6} fill="#8A5A32" />
      <path d="M130 30 q12 6 8 20 M142 80 q10 -4 14 10 M128 130 q14 4 16 16" stroke="#6B4A28" strokeWidth={4} strokeLinecap="round" fill="none" />
      <ellipse cx={142} cy={96} rx={12} ry={9} fill="#3B2A24" />
      <path d="M118 150 L84 168 L112 160Z" fill="#2F3338" />
      <ellipse cx={100} cy={110} rx={22} ry={44} fill="#2F3338" transform="rotate(14 100 110)" />
      <ellipse cx={98} cy={116} rx={12} ry={32} fill="#F4EEDB" transform="rotate(14 98 116)" />
      <path d="M92 90 l10 6 M88 104 l10 6 M88 120 l10 6" stroke="#fff" strokeWidth={3} strokeLinecap="round" />
      <path d="M110 128 l8 -4 M108 140 l8 -2" stroke="#E0463F" strokeWidth={5} strokeLinecap="round" />
      <path d="M118 108 L112 118 M118 122 L112 130" stroke="#2F3338" strokeWidth={3.5} strokeLinecap="round" />
      <circle cx={104} cy={58} r={18} fill="#F4EEDB" />
      <path d="M90 52 Q104 30 120 52 Q106 46 90 52Z" fill="#D63B3B" />
      <path d="M88 62 L58 74 L90 72Z" fill="#2F3338" />
      <Eye x={101} y={58} r={3.8} />
    </g>
  );
}
function Orel(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={58} />
      <path d="M30 168 Q60 146 120 150 Q160 152 176 168Z" fill="#9AA3AA" />
      <path d="M92 130 L96 160 M116 132 L116 160" stroke="#F2B33A" strokeWidth={7} strokeLinecap="round" />
      <path d="M86 160 l-8 8 M96 160 l-2 10 M114 160 l-10 8 M118 160 l6 9" stroke="#F2B33A" strokeWidth={4.5} strokeLinecap="round" />
      <path d="M62 120 Q22 124 10 168 Q52 150 78 140Z" fill="#4A3426" />
      <ellipse cx={100} cy={98} rx={44} ry={50} fill="#7A5230" />
      <ellipse cx={104} cy={112} rx={28} ry={34} fill="#C9A06B" />
      <path d="M62 82 Q34 100 40 140 Q70 130 84 100Z" fill="#5E3E22" />
      <path d="M70 100 q8 -4 14 2 M64 118 q8 -4 14 2" stroke="#8A6238" strokeWidth={3} fill="none" strokeLinecap="round" />
      <circle cx={112} cy={46} r={26} fill="#E0B05E" />
      <path d="M128 40 Q158 38 156 62 Q150 60 148 54 Q136 56 128 52Z" fill="#F2C94A" />
      <path d="M150 54 q6 6 0 12" stroke="#F2C94A" strokeWidth={5} fill="none" strokeLinecap="round" />
      <path d="M100 32 Q112 24 128 34" stroke="#3B2A24" strokeWidth={4} strokeLinecap="round" fill="none" />
      <Eye x={120} y={44} r={4.6} color="#2A1D14" />
    </g>
  );
}
function Golob(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={50} />
      {legs(92, 112, 144, '#E58E88', 4.5, 9)}
      <path d="M58 116 L24 138 L62 134Z" fill="#7C8993" />
      <ellipse cx={98} cy={116} rx={44} ry={34} fill="#A9B4BE" />
      <ellipse cx={104} cy={128} rx={30} ry={18} fill="#C3CCD4" />
      <path d="M66 112 Q94 96 118 124 Q92 144 66 130Z" fill="#8896A2" />
      <path d="M78 116 l8 -2 M84 126 l8 -2" stroke="#5E6A73" strokeWidth={4} strokeLinecap="round" />
      <path d="M118 98 Q124 76 136 70 L144 100Z" fill="#6FA48A" />
      <path d="M122 90 Q134 100 146 92 L142 104Z" fill="#B472A6" opacity={0.7} />
      <circle cx={138} cy={72} r={19} fill="#A9B4BE" />
      <path d="M152 70 L172 74 L152 80Z" fill="#6E747B" /><circle cx={156} cy={70} r={3.6} fill="#F4F1EA" />
      <circle cx={142} cy={67} r={5.6} fill="#F29E4C" /><circle cx={142.6} cy={67} r={2.8} fill="#1F2326" />
    </g>
  );
}
function Noj(): ReactNode {
  return (
    <g>
      <Shadow cx={96} rx={50} />
      <path d="M84 126 L80 170 M108 128 L110 170" stroke="#E9B5A8" strokeWidth={9} strokeLinecap="round" />
      <path d="M72 170 l-6 4 M72 170 l8 4 M110 170 l-4 4 M110 170 l10 3" stroke="#D99B8E" strokeWidth={5} strokeLinecap="round" />
      <path d="M50 112 Q30 88 54 70 Q70 92 78 106Z" fill="#F4F1EA" />
      <ellipse cx={92} cy={110} rx={42} ry={32} fill="#2F3338" />
      <path d="M52 100 Q36 112 46 128 Q62 124 66 108Z" fill="#F4F1EA" />
      <path d="M108 92 Q118 60 128 36" fill="none" stroke="#E9B5A8" strokeWidth={11} strokeLinecap="round" />
      <circle cx={132} cy={30} r={13} fill="#E9B5A8" />
      <path d="M140 28 L162 30 Q162 38 140 38Z" fill="#E58E88" />
      <circle cx={133} cy={25} r={5.6} fill="#fff" /><circle cx={134.5} cy={25} r={3} fill="#1F2326" />
    </g>
  );
}
function Pingvin(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={42} />
      <ellipse cx={80} cy={170} rx={17} ry={7} fill="#F29E4C" /><ellipse cx={122} cy={170} rx={17} ry={7} fill="#F29E4C" />
      <ellipse cx={100} cy={112} rx={46} ry={58} fill="#2B3A47" />
      <ellipse cx={100} cy={124} rx={30} ry={44} fill="#FBFAF6" />
      <path d="M58 100 Q36 130 50 154 Q66 130 66 106Z" fill="#2B3A47" /><path d="M142 100 Q164 130 150 154 Q134 130 134 106Z" fill="#2B3A47" />
      <path d="M72 64 Q70 80 80 88 Q100 76 120 88 Q132 80 128 64Z" fill="#FBFAF6" opacity={0} />
      <ellipse cx={78} cy={78} rx={11} ry={8} fill="#F6D048" transform="rotate(-20 78 78)" /><ellipse cx={122} cy={78} rx={11} ry={8} fill="#F6D048" transform="rotate(20 122 78)" />
      <path d="M90 78 L110 78 L100 98Z" fill="#F29E4C" />
      <Eye x={86} y={72} r={3.8} color="#fff" /><circle cx={86.5} cy={72} r={2} fill="#1F2326" />
      <Eye x={114} y={72} r={3.8} color="#fff" /><circle cx={114.5} cy={72} r={2} fill="#1F2326" />
    </g>
  );
}
function Galeb(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={48} />
      {legs(92, 112, 146, '#F29E4C', 4.5, 9)}
      <path d="M52 112 L22 130 L58 128Z" fill="#fff" />
      <ellipse cx={98} cy={116} rx={44} ry={32} fill="#FBFAF6" />
      <ellipse cx={104} cy={128} rx={30} ry={16} fill="#EEF0F2" />
      <path d="M58 102 Q92 90 126 116 Q96 134 58 122Z" fill="#9AA5AF" />
      <path d="M26 118 L66 108 L64 122Z" fill="#2F3338" />
      <path d="M120 100 Q126 80 134 72 L142 100Z" fill="#FBFAF6" />
      <circle cx={138} cy={74} r={19} fill="#FBFAF6" />
      <path d="M152 70 L176 76 Q168 86 152 82Z" fill="#F6C23A" /><circle cx={166} cy={80} r={2.6} fill="#E0463F" />
      <Eye x={143} y={69} r={4} />
    </g>
  );
}

export const BIRDS: Record<string, () => ReactNode> = {
  kokos: Kokos, petelin: Petelin, raca: Raca, gos: Gos, piscancek: Piscancek, racka: Racka, sova: Sova, lastovka: Lastovka, zolna: Zolna,
  orel: Orel, golob: Golob, noj: Noj, pingvin: Pingvin, galeb: Galeb,
};
export { INK };
