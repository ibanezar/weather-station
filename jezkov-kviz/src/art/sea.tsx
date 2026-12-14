import type { ReactNode } from 'react';
import { Eye, Shadow, Blush, INK } from './parts';

function Kit(): ReactNode {
  return (
    <g>
      <path d="M118 44 q-6 -18 -16 -22 M118 44 q6 -18 16 -22 M118 44 l0 -26" stroke="#9ED8EE" strokeWidth={5} strokeLinecap="round" fill="none" />
      <path d="M20 112 C 30 90 60 80 94 82 C 140 84 178 96 184 124 C 188 144 160 156 126 154 C 80 154 38 148 20 112Z" fill="#4E7FB0" />
      <path d="M36 128 C 80 150 140 150 180 132 C 182 150 150 158 120 156 C 80 156 50 148 36 128Z" fill="#CFE3F0" />
      <path d="M50 134 q30 8 60 8 M56 142 q30 6 60 6" stroke="#A9C6DB" strokeWidth={2.4} strokeLinecap="round" fill="none" />
      <path d="M26 114 L6 78 Q22 74 40 98Z" fill="#3E6A99" /><path d="M14 112 L0 118 L28 124Z" fill="#3E6A99" />
      <path d="M96 140 q18 24 34 14 q-6 -12 -20 -16Z" fill="#3E6A99" />
      <circle cx={158} cy={112} r={5.2} fill="#fff" /><circle cx={159.4} cy={112.4} r={3} fill={INK} />
      <path d="M144 130 Q166 140 180 128" fill="none" stroke="#2D5A85" strokeWidth={3.2} strokeLinecap="round" />
      <path d="M0 162 q25 -10 50 0 t50 0 t50 0 t50 0 V200 H0Z" fill="#8FCDE6" opacity={0.7} />
    </g>
  );
}
function MorskiPes(): ReactNode {
  return (
    <g>
      <path d="M0 168 q25 -9 50 0 t50 0 t50 0 t50 0 V200 H0Z" fill="#8FCDE6" opacity={0.6} />
      <path d="M92 70 L100 22 Q112 40 128 76Z" fill="#6E7F8D" />
      <path d="M26 100 C 40 80 70 74 104 78 C 150 82 184 100 186 120 C 184 142 150 150 112 148 C 70 150 40 142 26 120Z" fill="#8FA1AF" />
      <path d="M36 122 C 80 146 140 148 184 126 C 176 146 148 152 112 150 C 76 152 48 146 36 122Z" fill="#EEF2F5" />
      <path d="M30 108 L2 60 Q22 66 52 92Z" fill="#6E7F8D" /><path d="M30 118 L4 150 Q24 146 50 128Z" fill="#6E7F8D" />
      <path d="M92 142 q8 26 36 22 q-10 -12 -18 -22Z" fill="#6E7F8D" />
      <path d="M126 130 l8 -14 l8 14 l8 -14 l8 14 l8 -12" fill="#fff" stroke="#fff" strokeWidth={2} strokeLinejoin="round" />
      <path d="M124 130 Q156 142 186 124" fill="none" stroke="#5E6F7C" strokeWidth={3} strokeLinecap="round" />
      <circle cx={150} cy={104} r={5} fill="#fff" /><circle cx={151.4} cy={104.4} r={3} fill={INK} />
      <path d="M118 108 q4 8 0 16 M126 108 q4 8 0 16" stroke="#6E7F8D" strokeWidth={2.6} strokeLinecap="round" fill="none" />
    </g>
  );
}
function Hobotnica(): ReactNode {
  return (
    <g>
      <Shadow cx={100} cy={176} rx={56} />
      <g fill="none" stroke="#9B6FD1" strokeWidth={13} strokeLinecap="round">
        <path d="M70 112 C 40 120 24 140 26 160 C 28 170 40 172 44 164" />
        <path d="M80 120 C 62 140 58 160 64 172" />
        <path d="M92 124 C 88 146 92 164 100 172" />
        <path d="M108 124 C 112 146 108 164 100 172" opacity={0} />
        <path d="M120 120 C 138 140 142 160 136 172" />
        <path d="M130 112 C 160 120 176 140 174 160 C 172 170 160 172 156 164" />
        <path d="M108 124 C 118 148 124 168 116 172" />
        <path d="M72 122 C 48 150 40 162 46 172" opacity={0} />
      </g>
      <g fill="#C9AAE8">
        {[[34, 140], [44, 152], [66, 150], [64, 164], [136, 150], [134, 164], [166, 140], [156, 152], [100, 150], [92, 162]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={2.6} />)}
      </g>
      <ellipse cx={100} cy={80} rx={50} ry={50} fill="#A97DDC" />
      <ellipse cx={100} cy={60} rx={28} ry={18} fill="#BFA0E8" opacity={0.6} />
      <Eye x={82} y={90} r={7.4} /><Eye x={118} y={90} r={7.4} />
      <path d="M90 108 Q100 118 110 108" fill="none" stroke="#6E4AA0" strokeWidth={3.4} strokeLinecap="round" />
      <Blush x={68} y={104} r={5} /><Blush x={132} y={104} r={5} />
    </g>
  );
}
function Delfin(): ReactNode {
  return (
    <g>
      <path d="M0 162 q25 -10 50 0 t50 0 t50 0 t50 0 V200 H0Z" fill="#8FCDE6" opacity={0.7} />
      <path d="M26 66 C 34 40 60 40 74 60 C 96 60 130 74 148 96 C 160 108 164 124 160 136 C 134 130 100 122 76 98 C 56 100 36 92 26 66Z" fill="#6D96B8" transform="rotate(8 100 100)" />
      <path d="M60 84 C 96 112 130 130 160 136 C 150 142 120 138 90 120 C 74 110 64 98 60 84Z" fill="#DCEAF3" transform="rotate(8 100 100)" />
      <path d="M26 66 C 14 56 10 40 14 28 C 28 34 36 46 40 58Z" fill="#587FA0" transform="rotate(8 100 100)" />
      <path d="M96 80 Q92 50 118 44 Q112 66 118 84Z" fill="#587FA0" transform="rotate(8 100 100)" />
      <path d="M150 112 L184 124 Q176 134 158 130Z" fill="#6D96B8" />
      <path d="M96 118 q-4 24 12 30 q4 -14 -2 -28Z" fill="#587FA0" />
      <circle cx={148} cy={110} r={4.6} fill={INK} /><circle cx={149.4} cy={108.6} r={1.6} fill="#fff" />
      <path d="M152 126 Q168 130 176 124" fill="none" stroke="#3E6A89" strokeWidth={2.8} strokeLinecap="round" />
      <circle cx={30} cy={36} r={4} fill="#CFEAF6" /><circle cx={50} cy={24} r={3} fill="#CFEAF6" /><circle cx={18} cy={54} r={3} fill="#CFEAF6" />
    </g>
  );
}
function Rakovica(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <g stroke="#C94A3F" strokeWidth={6.5} strokeLinecap="round" fill="none">
        <path d="M56 136 L28 150 L20 170 M62 146 L40 168 L36 182 M144 136 L172 150 L180 170 M138 146 L160 168 L164 182" />
      </g>
      <path d="M52 108 C 30 100 12 80 22 56 C 34 52 52 58 60 74 C 54 82 62 94 70 98Z" fill="#E0594A" />
      <path d="M22 56 C 28 70 38 72 50 70 L40 86 C 28 88 18 74 22 56Z" fill="#C94A3F" opacity={0.0} />
      <path d="M22 56 L36 70 L28 78Z" fill="#F4F1EA" opacity={0} />
      <path d="M148 108 C 170 100 188 80 178 56 C 166 52 148 58 140 74 C 146 82 138 94 130 98Z" fill="#E0594A" />
      <path d="M24 60 Q40 62 52 74 L40 80Z M176 60 Q160 62 148 74 L160 80Z" fill="#B53A30" opacity={0.0} />
      <path d="M22 56 Q34 54 44 62 Q36 70 28 76 Q18 68 22 56Z" fill="#F4F1EA" opacity={0} />
      <ellipse cx={100} cy={134} rx={58} ry={38} fill="#E8695A" />
      <ellipse cx={100} cy={126} rx={40} ry={22} fill="#F28A7C" opacity={0.7} />
      <path d="M92 96 L92 78 M108 96 L108 78" stroke="#C94A3F" strokeWidth={5} strokeLinecap="round" />
      <circle cx={92} cy={74} r={9} fill="#fff" /><circle cx={108} cy={74} r={9} fill="#fff" />
      <circle cx={93} cy={75} r={5} fill={INK} /><circle cx={109} cy={75} r={5} fill={INK} />
      <path d="M86 140 Q100 152 114 140" fill="none" stroke="#B53A30" strokeWidth={3.6} strokeLinecap="round" />
    </g>
  );
}
function MorskiKonjicek(): ReactNode {
  return (
    <g>
      <path d="M112 70 C 84 80 76 112 98 128 C 118 142 112 164 92 164 C 74 164 72 146 84 144" fill="none" stroke="#F2A33A" strokeWidth={26} strokeLinecap="round" />
      <path d="M92 164 C 74 166 66 150 78 142" fill="none" stroke="#F2A33A" strokeWidth={13} strokeLinecap="round" />
      <ellipse cx={100} cy={100} rx={26} ry={34} fill="#F2A33A" transform="rotate(8 100 100)" />
      <ellipse cx={110} cy={104} rx={14} ry={26} fill="#FBD28A" transform="rotate(8 110 104)" />
      <path d="M86 82 q-8 6 -6 16 M84 102 q-8 6 -6 16 M92 120 q-8 6 -4 14" stroke="#D9822E" strokeWidth={3.6} fill="none" strokeLinecap="round" />
      <path d="M72 96 Q54 90 56 70 Q74 72 80 94Z" fill="#F7C873" />
      <circle cx={122} cy={56} r={20} fill="#F2A33A" />
      <path d="M134 54 L166 52 Q172 58 166 64 L136 68Z" fill="#F2A33A" />
      <path d="M110 40 q-4 -14 4 -18 M122 38 q0 -14 10 -14 M100 46 q-10 -8 -6 -18" stroke="#E58E3A" strokeWidth={4.4} fill="none" strokeLinecap="round" />
      <Eye x={124} y={52} r={5} />
      <Blush x={122} y={66} r={3.6} />
      <circle cx={160} cy={100} r={4} fill="#CFEAF6" /><circle cx={172} cy={84} r={3} fill="#CFEAF6" /><circle cx={36} cy={90} r={3.4} fill="#CFEAF6" />
    </g>
  );
}
function Meduza(): ReactNode {
  return (
    <g>
      <g fill="none" stroke="#C99AE8" strokeWidth={6} strokeLinecap="round">
        <path d="M62 104 C 52 124 72 134 60 156 C 56 164 60 170 66 172" />
        <path d="M82 108 C 76 130 92 140 84 162" />
        <path d="M100 108 C 98 132 110 142 102 170" />
        <path d="M118 108 C 124 130 108 140 116 162" />
        <path d="M138 104 C 148 124 128 134 140 156 C 144 164 140 170 134 172" />
      </g>
      <path d="M32 100 C 30 46 70 24 100 24 C 130 24 170 46 168 100 Q 150 112 134 100 Q 118 112 100 100 Q 82 112 66 100 Q 48 112 32 100Z" fill="#D4A5F0" />
      <path d="M52 66 C 56 46 78 36 96 36" fill="none" stroke="#fff" strokeWidth={6} strokeLinecap="round" opacity={0.6} />
      <circle cx={100} cy={30} r={0} />
      <Eye x={82} y={74} r={5.4} /><Eye x={118} y={74} r={5.4} />
      <path d="M92 88 Q100 96 108 88" fill="none" stroke="#7B4AA6" strokeWidth={3.2} strokeLinecap="round" />
      <Blush x={68} y={86} r={4.6} /><Blush x={132} y={86} r={4.6} />
      <circle cx={30} cy={60} r={4} fill="#CFEAF6" /><circle cx={176} cy={50} r={3} fill="#CFEAF6" />
    </g>
  );
}
function Skoljka(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={62} />
      <path d="M100 168 L36 138 C 24 90 56 40 100 38 C 144 40 176 90 164 138Z" fill="#F4B4A0" />
      <g stroke="#E58E7A" strokeWidth={4} strokeLinecap="round" fill="none">
        <path d="M100 168 L100 40 M100 168 L62 48 M100 168 L38 80 M100 168 L28 118 M100 168 L138 48 M100 168 L162 80 M100 168 L172 118" />
      </g>
      <path d="M36 138 Q100 176 164 138 Q168 150 150 160 Q100 184 50 160 Q32 150 36 138Z" fill="#F9D0C0" />
      <path d="M72 168 Q100 190 128 168Z" fill="#E58E7A" opacity={0.6} />
      <circle cx={100} cy={124} r={17} fill="#FBFAF6" />
      <circle cx={95} cy={118} r={5.4} fill="#fff" />
    </g>
  );
}
function Tjulenj(): ReactNode {
  return (
    <g>
      <path d="M0 168 Q50 150 100 160 Q150 150 200 168 V200 H0Z" fill="#DCEEF7" />
      <Shadow cx={100} cy={176} rx={0} />
      <path d="M22 150 Q50 148 76 136 Q100 120 124 122 Q150 124 156 142 Q160 160 134 164 L36 166 Q16 164 22 150Z" fill="#8B97A3" />
      <path d="M54 150 Q96 162 150 152 Q154 162 134 164 L48 164Z" fill="#B7C0C9" />
      <path d="M24 152 L4 142 L8 166Z" fill="#7A8692" />
      <path d="M100 148 q14 22 36 14 q-8 -10 -18 -14Z" fill="#7A8692" />
      <Spots />
      <circle cx={142} cy={100} r={28} fill="#8B97A3" />
      <ellipse cx={156} cy={114} rx={18} ry={13} fill="#C9D1D8" />
      <ellipse cx={168} cy={108} rx={5.4} ry={4} fill={INK} />
      <path d="M156 122 q8 4 14 -2" stroke={INK} strokeWidth={2} fill="none" strokeLinecap="round" />
      <path d="M160 116 l22 -4 M160 120 l22 4" stroke="#fff" strokeWidth={1.8} strokeLinecap="round" />
      <Eye x={146} y={92} r={5.2} />
    </g>
  );
}
function Spots(): ReactNode {
  return <g fill="#6E7A86" opacity={0.7}><circle cx={60} cy={150} r={4} /><circle cx={84} cy={142} r={3.4} /><circle cx={108} cy={140} r={4.4} /><circle cx={72} cy={158} r={3} /></g>;
}
function Rak(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <path d="M156 132 C 178 128 190 110 184 92" fill="none" stroke="#C94A3F" strokeWidth={0} />
      <path d="M26 138 C 6 130 4 110 16 98 L34 120Z" fill="#B53A30" />
      <path d="M22 138 L2 168 L22 166 L16 150Z M34 144 L24 176 L42 166Z" fill="#D5594C" />
      <g stroke="#C94A3F" strokeWidth={5.4} strokeLinecap="round" fill="none"><path d="M62 150 L52 172 M80 154 L74 174 M98 154 L96 174 M114 150 L118 170" /></g>
      <ellipse cx={72} cy={134} rx={46} ry={24} fill="#E0594A" />
      <path d="M50 118 q-4 16 0 32 M68 114 q-4 20 0 40 M86 114 q-4 20 0 40" stroke="#C94A3F" strokeWidth={4} strokeLinecap="round" fill="none" />
      <ellipse cx={128} cy={118} rx={30} ry={20} fill="#E8695A" />
      <path d="M144 106 C 168 84 190 78 194 56 C 178 58 160 70 150 88Z" fill="#E0594A" />
      <path d="M144 118 C 170 112 188 126 196 148 C 176 140 162 138 146 134Z" fill="#E0594A" />
      <path d="M170 76 L192 56 L182 80Z" fill="#F4F1EA" opacity={0} />
      <path d="M150 92 C 168 78 184 70 194 56 L184 76 C 176 88 164 98 156 106Z" fill="#C94A3F" opacity={0.6} />
      <path d="M110 108 L100 82 M120 106 L124 82" stroke="#C94A3F" strokeWidth={4} strokeLinecap="round" />
      <circle cx={100} cy={78} r={7} fill="#fff" /><circle cx={124} cy={78} r={7} fill="#fff" />
      <circle cx={101} cy={79} r={3.8} fill={INK} /><circle cx={125} cy={79} r={3.8} fill={INK} />
    </g>
  );
}
function Mroz(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={62} />
      <path d="M20 152 Q36 112 90 108 Q150 106 168 132 Q180 156 150 166 L40 168 Q14 166 20 152Z" fill="#A9794F" />
      <path d="M22 152 L4 142 L8 168Z" fill="#8F6340" />
      <path d="M104 148 q16 22 38 14 q-8 -10 -18 -14Z" fill="#8F6340" />
      <circle cx={140} cy={96} r={34} fill="#A9794F" />
      <ellipse cx={154} cy={112} rx={26} ry={20} fill="#D8B48C" />
      <circle cx={146} cy={106} r={2.4} fill="#6B4A28" opacity={0} />
      <ellipse cx={170} cy={104} rx={6} ry={4.4} fill={INK} />
      <path d="M142 118 l-2 52 M156 120 l2 52" stroke="#FBF4E6" strokeWidth={7} strokeLinecap="round" />
      <g stroke="#6B4A28" strokeWidth={2.2} strokeLinecap="round"><path d="M150 112 l-8 -2 M150 116 l-9 2 M162 112 l8 -2 M162 116 l9 2" /></g>
      <Eye x={146} y={84} r={5} />
    </g>
  );
}
function Zelva(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <path d="M44 132 L30 170 L56 168 L68 140Z" fill="#8DBE6B" /><path d="M120 138 L124 170 L152 168 L146 134Z" fill="#8DBE6B" />
      <path d="M32 140 Q20 140 14 152 Q28 150 40 148Z" fill="#8DBE6B" />
      <path d="M144 124 Q172 108 184 90 Q196 82 190 70 Q170 62 160 84 Q150 100 138 112Z" fill="#9CCB76" />
      <circle cx={178} cy={78} r={17} fill="#9CCB76" />
      <Eye x={184} y={74} r={4} />
      <path d="M180 88 Q188 90 194 84" fill="none" stroke="#5A8A3F" strokeWidth={2.4} strokeLinecap="round" />
      <path d="M26 144 C 26 78 80 52 100 52 C 126 52 164 82 164 144Z" fill="#8A6A3A" />
      <path d="M26 144 C 26 78 80 52 100 52 C 126 52 164 82 164 144Z" fill="#B58A4A" />
      <g fill="none" stroke="#8A6A3A" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round">
        <path d="M100 58 L100 142 M62 76 L72 142 M138 76 L128 142 M40 100 L160 100 M34 124 L166 124" />
      </g>
      <path d="M26 144 L164 144 L158 154 Q94 164 32 154Z" fill="#F0DDB4" />
    </g>
  );
}
function Krokodil(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={70} />
      <path d="M2 136 C 20 120 40 124 54 124 L56 148 C 38 150 18 148 2 136Z" fill="#4E9A58" />
      <path d="M44 128 C 60 104 110 100 134 112 L134 150 L50 152Z" fill="#5BAA63" />
      <path d="M50 152 L134 150 L130 156 L56 160Z" fill="#CFE3A8" />
      <path d="M130 108 C 150 100 176 104 196 120 L198 134 C 176 128 150 130 130 138Z" fill="#5BAA63" />
      <path d="M130 138 C 150 130 178 130 198 134 L194 148 C 170 150 148 150 132 150Z" fill="#CFE3A8" />
      <path d="M146 130 l4 6 l4 -6 M160 130 l4 6 l4 -6 M174 131 l4 6 l4 -6 M186 132 l4 6 l3 -5" fill="#fff" stroke="#fff" strokeWidth={1.4} />
      <circle cx={134} cy={102} r={13} fill="#5BAA63" />
      <circle cx={134} cy={100} r={6} fill="#F6E27A" /><ellipse cx={135} cy={100} rx={1.8} ry={4.2} fill="#1F2326" />
      <circle cx={190} cy={118} r={2} fill="#2F6B43" />
      <path d="M62 114 l6 -10 l6 10 M84 108 l6 -10 l6 10 M106 106 l6 -10 l6 10" fill="#3F8F5A" />
      <ellipse cx={70} cy={160} rx={14} ry={7} fill="#4E9A58" /><ellipse cx={116} cy={162} rx={14} ry={7} fill="#4E9A58" />
    </g>
  );
}

export const SEA: Record<string, () => ReactNode> = {
  kit: Kit, morskipes: MorskiPes, hobotnica: Hobotnica, delfin: Delfin, rakovica: Rakovica, morskikonjicek: MorskiKonjicek, meduza: Meduza,
  skoljka: Skoljka, tjulenj: Tjulenj, rak: Rak, mroz: Mroz, zelva: Zelva, krokodil: Krokodil,
};
