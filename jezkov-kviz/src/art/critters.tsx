import type { ReactNode } from 'react';
import { Eye, Shadow, Blush, INK } from './parts';
import { Pik } from './pik';

function Jez(): ReactNode { return <Pik pose="plain" />; }

function Zaba(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <ellipse cx={100} cy={168} rx={62} ry={9} fill="#7BC0D6" opacity={0.5} />
      <ellipse cx={46} cy={160} rx={22} ry={9} fill="#3F8F5A" transform="rotate(-10 46 160)" />
      <ellipse cx={154} cy={160} rx={22} ry={9} fill="#3F8F5A" transform="rotate(10 154 160)" />
      <ellipse cx={100} cy={128} rx={52} ry={40} fill="#5DB36B" />
      <ellipse cx={100} cy={146} rx={34} ry={24} fill="#C9E8A8" />
      <path d="M60 140 Q44 150 50 166 Q70 160 80 148Z" fill="#4C9F5C" /><path d="M140 140 Q156 150 150 166 Q130 160 120 148Z" fill="#4C9F5C" />
      <circle cx={70} cy={86} r={20} fill="#5DB36B" /><circle cx={130} cy={86} r={20} fill="#5DB36B" />
      <circle cx={70} cy={84} r={13} fill="#fff" /><circle cx={130} cy={84} r={13} fill="#fff" />
      <circle cx={72} cy={85} r={7.5} fill={INK} /><circle cx={128} cy={85} r={7.5} fill={INK} />
      <circle cx={74} cy={82} r={2.6} fill="#fff" /><circle cx={130} cy={82} r={2.6} fill="#fff" />
      <path d="M64 120 Q100 150 136 120" fill="none" stroke="#2F6B43" strokeWidth={4} strokeLinecap="round" />
      <circle cx={92} cy={110} r={2} fill="#2F6B43" /><circle cx={108} cy={110} r={2} fill="#2F6B43" />
      <Blush x={58} y={118} r={5} /><Blush x={142} y={118} r={5} />
    </g>
  );
}
function Kaca(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <path d="M30 158 C 30 130 80 142 100 150 C 130 160 170 156 166 128 C 164 108 138 112 130 94" fill="none" stroke="#6DBE62" strokeWidth={26} strokeLinecap="round" />
      <path d="M30 158 C 30 130 80 142 100 150 C 130 160 170 156 166 128 C 164 108 138 112 130 94" fill="none" stroke="#9AD97E" strokeWidth={10} strokeLinecap="round" opacity={0.7} />
      {[[52, 146], [78, 148], [106, 156], [134, 158], [160, 142], [158, 118]].map(([x, y], i) => <ellipse key={i} cx={x} cy={y} rx={6} ry={9} fill="#3F8F5A" transform={`rotate(${i * 25} ${x} ${y})`} />)}
      <circle cx={126} cy={80} r={22} fill="#6DBE62" />
      <path d="M142 88 L170 92 M170 92 l8 -5 M170 92 l8 5" stroke="#E0463F" strokeWidth={3} strokeLinecap="round" fill="none" />
      <Eye x={130} y={74} r={4.6} />
      <Blush x={118} y={88} r={4} />
    </g>
  );
}
function Cebela(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={44} />
      <ellipse cx={86} cy={64} rx={22} ry={34} fill="#CFE9F5" opacity={0.85} transform="rotate(-24 86 64)" />
      <ellipse cx={118} cy={58} rx={18} ry={30} fill="#E0F1FA" opacity={0.8} transform="rotate(20 118 58)" />
      <ellipse cx={92} cy={118} rx={50} ry={34} fill="#FFD166" />
      <path d="M70 90 q-8 28 0 56 M92 86 q-6 32 0 66 M114 90 q-6 28 0 56" stroke="#3B2F2A" strokeWidth={10} strokeLinecap="round" fill="none" />
      <path d="M44 120 L24 124 L44 130Z" fill="#3B2F2A" />
      <circle cx={140} cy={112} r={26} fill="#FFD166" />
      <path d="M132 90 q-4 -16 -12 -18 M146 88 q4 -16 12 -18" stroke="#3B2F2A" strokeWidth={3.4} strokeLinecap="round" fill="none" />
      <circle cx={120} cy={72} r={3.5} fill="#3B2F2A" /><circle cx={158} cy={70} r={3.5} fill="#3B2F2A" />
      <Eye x={146} y={106} r={5} />
      <path d="M140 124 Q150 132 160 124" fill="none" stroke="#3B2F2A" strokeWidth={3} strokeLinecap="round" />
      <Blush x={136} y={120} r={4} />
      <path d="M80 152 l-4 14 M98 154 l0 14 M116 150 l6 14" stroke="#3B2F2A" strokeWidth={3.6} strokeLinecap="round" />
    </g>
  );
}
function Muha(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={44} />
      <ellipse cx={92} cy={66} rx={26} ry={42} fill="#D6ECF5" opacity={0.8} transform="rotate(-30 92 66)" />
      <ellipse cx={122} cy={62} rx={20} ry={36} fill="#E6F4FA" opacity={0.85} transform="rotate(24 122 62)" />
      <ellipse cx={86} cy={118} rx={46} ry={28} fill="#3F4A52" />
      <path d="M62 100 q8 18 0 36 M84 94 q8 24 0 48" stroke="#59666F" strokeWidth={5} fill="none" strokeLinecap="round" />
      <ellipse cx={72} cy={112} rx={10} ry={6} fill="#6E7C86" opacity={0.7} />
      <circle cx={134} cy={110} r={24} fill="#3F4A52" />
      <ellipse cx={142} cy={100} rx={14} ry={17} fill="#D6453F" /><ellipse cx={144} cy={96} rx={5} ry={7} fill="#F28C85" opacity={0.7} />
      <path d="M146 128 l12 6" stroke="#3F4A52" strokeWidth={5} strokeLinecap="round" />
      <path d="M62 140 l-8 24 M82 144 l-4 24 M104 144 l4 24" stroke="#3F4A52" strokeWidth={4} strokeLinecap="round" />
    </g>
  );
}
function Metulj(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={46} />
      <path d="M100 100 C 58 30 6 52 22 102 C 28 122 70 124 100 108Z" fill="#F29E4C" />
      <path d="M100 100 C 142 30 194 52 178 102 C 172 122 130 124 100 108Z" fill="#F29E4C" />
      <path d="M100 112 C 66 118 30 130 44 158 C 62 172 94 140 100 122Z" fill="#5BA8D9" />
      <path d="M100 112 C 134 118 170 130 156 158 C 138 172 106 140 100 122Z" fill="#5BA8D9" />
      <circle cx={46} cy={80} r={9} fill="#FFD166" /><circle cx={154} cy={80} r={9} fill="#FFD166" />
      <circle cx={46} cy={80} r={4.4} fill="#fff" /><circle cx={154} cy={80} r={4.4} fill="#fff" />
      <circle cx={62} cy={140} r={6} fill="#fff" opacity={0.85} /><circle cx={138} cy={140} r={6} fill="#fff" opacity={0.85} />
      <path d="M22 102 C 28 122 70 124 100 108" fill="none" stroke="#B5651D" strokeWidth={3} opacity={0.5} />
      <rect x={94} y={78} width={12} height={74} rx={6} fill="#4A3A36" />
      <circle cx={100} cy={72} r={11} fill="#4A3A36" />
      <path d="M96 64 Q86 40 70 38 M104 64 Q114 40 130 38" stroke="#4A3A36" strokeWidth={3} fill="none" strokeLinecap="round" />
      <circle cx={70} cy={38} r={3.6} fill="#4A3A36" /><circle cx={130} cy={38} r={3.6} fill="#4A3A36" />
      <circle cx={96} cy={71} r={2.6} fill="#fff" /><circle cx={104} cy={71} r={2.6} fill="#fff" />
    </g>
  );
}
function Mravlja(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <g stroke="#6B2E22" strokeWidth={4.6} strokeLinecap="round" fill="none">
        <path d="M84 118 L58 98 L48 130 M98 124 L100 160 L84 170 M110 122 L136 150 L150 172 M84 112 L74 92 L56 90" />
        <path d="M132 100 L142 70 L162 62 M138 106 L168 90 L178 104" />
      </g>
      <ellipse cx={46} cy={112} rx={30} ry={24} fill="#B5453A" />
      <ellipse cx={92} cy={116} rx={20} ry={15} fill="#C9564A" />
      <circle cx={136} cy={102} r={21} fill="#B5453A" />
      <Eye x={144} y={96} r={4.4} />
      <path d="M142 112 Q150 118 158 112" fill="none" stroke="#6B2E22" strokeWidth={3} strokeLinecap="round" />
      <ellipse cx={34} cy={104} rx={9} ry={5} fill="#D9695C" opacity={0.7} />
    </g>
  );
}
function Polz(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <path d="M22 168 Q22 142 52 142 L146 142 Q170 142 168 124 L160 92" fill="none" stroke="#B9C99A" strokeWidth={26} strokeLinecap="round" opacity={0} />
      <path d="M26 164 Q26 148 56 148 L148 150 Q172 148 168 126 L164 98 Q164 86 156 88 L150 94 L148 120" fill="none" stroke="#C7D3A8" strokeWidth={0} />
      <path d="M20 170 L150 170 Q172 168 168 148 L164 100 Q164 84 152 86 Q142 90 146 104 L148 130 Q146 142 130 142 L30 142 Q16 150 20 170Z" fill="#C7D3A8" />
      <circle cx={92} cy={96} r={52} fill="#E0904A" />
      <circle cx={92} cy={96} r={38} fill="#EDA862" />
      <circle cx={92} cy={96} r={25} fill="#E0904A" />
      <circle cx={92} cy={96} r={12} fill="#EDA862" />
      <path d="M92 96 m-12 0 a12 12 0 1 1 12 12 a20 20 0 1 0 -20 -20" fill="none" stroke="#B3622D" strokeWidth={2.4} opacity={0.5} />
      <path d="M156 88 L150 56 M168 90 L180 62" stroke="#C7D3A8" strokeWidth={5} strokeLinecap="round" />
      <circle cx={150} cy={54} r={6.5} fill="#C7D3A8" /><circle cx={181} cy={60} r={6.5} fill="#C7D3A8" />
      <circle cx={151} cy={53} r={3.2} fill={INK} /><circle cx={182} cy={59} r={3.2} fill={INK} />
      <path d="M154 108 Q164 116 174 108" fill="none" stroke="#7E8F5E" strokeWidth={2.6} strokeLinecap="round" />
      <Blush x={152} y={104} r={3.6} />
    </g>
  );
}
function Dezevnik(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <path d="M10 172 Q100 140 190 172Z" fill="#8A6A4A" />
      <path d="M20 172 Q100 152 180 172Z" fill="#755838" />
      <path d="M22 152 C 40 112 60 112 70 140 C 80 168 100 168 112 138 C 122 112 144 108 154 128 C 160 140 166 142 172 134" fill="none" stroke="#E5958B" strokeWidth={17} strokeLinecap="round" />
      <path d="M22 152 C 40 112 60 112 70 140 C 80 168 100 168 112 138 C 122 112 144 108 154 128 C 160 140 166 142 172 134" fill="none" stroke="#F2B0A6" strokeWidth={6} strokeLinecap="round" opacity={0.8} />
      <path d="M118 120 l-4 16 M126 116 l-4 16" stroke="#D9766B" strokeWidth={5} />
      <path d="M44 120 l4 20 M56 118 l4 20 M90 150 l4 12 M100 152 l4 12" stroke="#D9766B" strokeWidth={2.6} strokeLinecap="round" opacity={0.6} />
      <Eye x={166} y={128} r={3.2} />
      <path d="M166 142 Q172 146 178 142" fill="none" stroke="#B2564C" strokeWidth={2.6} strokeLinecap="round" />
    </g>
  );
}
function Pajek(): ReactNode {
  return (
    <g>
      <path d="M100 0 L100 54" stroke="#C9D3D9" strokeWidth={2.4} />
      <Shadow cx={100} rx={0} />
      <g stroke="#3B3340" strokeWidth={5.4} strokeLinecap="round" fill="none">
        <path d="M82 104 L50 84 L24 110 M80 112 L42 118 L22 148 M82 124 L52 148 L40 176 M90 130 L74 162 L66 186" />
        <path d="M118 104 L150 84 L176 110 M120 112 L158 118 L178 148 M118 124 L148 148 L160 176 M110 130 L126 162 L134 186" />
      </g>
      <ellipse cx={100} cy={124} rx={30} ry={34} fill="#6B4A7A" />
      <path d="M100 96 L100 150 M82 112 L118 112 M80 130 L120 130" stroke="#E0A0C8" strokeWidth={4} strokeLinecap="round" opacity={0.7} />
      <circle cx={100} cy={80} r={20} fill="#3B3340" />
      <circle cx={92} cy={76} r={6.4} fill="#fff" /><circle cx={108} cy={76} r={6.4} fill="#fff" />
      <circle cx={93} cy={77} r={3.4} fill="#1F2326" /><circle cx={109} cy={77} r={3.4} fill="#1F2326" />
      <path d="M92 90 Q100 98 108 90" fill="none" stroke="#E0A0C8" strokeWidth={2.6} strokeLinecap="round" />
    </g>
  );
}
function Gosenica(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={62} />
      <path d="M20 168 Q60 150 100 160 Q150 170 190 156" fill="none" stroke="#6EA84A" strokeWidth={5} strokeLinecap="round" opacity={0} />
      {[0, 1, 2, 3, 4].map((i) => (
        <g key={i}>
          <circle cx={32 + i * 28} cy={142 - (i % 2) * 4} r={19} fill={i % 2 ? '#78C257' : '#8BCF63'} />
          <path d={`M${32 + i * 28} ${158 - (i % 2) * 4} l0 12`} stroke="#4C8A3A" strokeWidth={4} strokeLinecap="round" />
        </g>
      ))}
      <circle cx={158} cy={128} r={26} fill="#F2B33A" />
      <path d="M148 106 q-4 -14 -12 -14 M168 106 q4 -14 12 -14" stroke="#B3763F" strokeWidth={3.4} fill="none" strokeLinecap="round" />
      <circle cx={136} cy={92} r={3.6} fill="#B3763F" /><circle cx={180} cy={92} r={3.6} fill="#B3763F" />
      <Eye x={150} y={122} r={4.8} /><Eye x={168} y={122} r={4.8} />
      <path d="M150 138 Q159 148 168 138" fill="none" stroke="#B3763F" strokeWidth={3} strokeLinecap="round" />
      <Blush x={144} y={134} r={3.6} />
    </g>
  );
}
function Paglavec(): ReactNode {
  return (
    <g>
      <rect x={0} y={60} width={200} height={140} fill="#BFE3F2" opacity={0.55} />
      <path d="M0 60 q25 -9 50 0 t50 0 t50 0 t50 0" fill="none" stroke="#8FCDE6" strokeWidth={3} />
      <path d="M20 120 Q60 100 96 116 Q70 132 22 128Z" fill="#3F4A52" opacity={0} />
      <path d="M96 118 C 66 96 30 112 12 132 C 34 130 60 134 94 138Z" fill="#4A5560" />
      <ellipse cx={122} cy={122} rx={42} ry={34} fill="#4A5560" />
      <ellipse cx={128} cy={134} rx={26} ry={16} fill="#6E7C86" opacity={0.8} />
      <Eye x={140} y={112} r={5.4} color="#F4F1EA" /><circle cx={141.5} cy={112.5} r={3} fill="#1F2326" />
      <path d="M150 128 Q160 134 168 128" fill="none" stroke="#2F3338" strokeWidth={3} strokeLinecap="round" />
      <circle cx={30} cy={90} r={5} fill="#fff" opacity={0.7} /><circle cx={44} cy={76} r={3.4} fill="#fff" opacity={0.7} /><circle cx={160} cy={84} r={4} fill="#fff" opacity={0.7} />
    </g>
  );
}
function Riba(): ReactNode {
  return (
    <g>
      <Shadow cx={100} cy={176} rx={0} />
      <path d="M30 100 L8 70 L12 130Z" fill="#F29E4C" transform="translate(8 0)" />
      <path d="M78 54 Q100 28 124 54Z" fill="#F29E4C" />
      <path d="M96 140 Q110 164 126 146Z" fill="#F29E4C" />
      <ellipse cx={100} cy={100} rx={70} ry={46} fill="#5BA8D9" />
      <path d="M44 100 Q100 150 156 100 Q100 130 44 100Z" fill="#8CC8EA" opacity={0.9} />
      <path d="M62 78 q8 22 0 44 M82 70 q8 30 0 60 M102 70 q8 30 0 60" stroke="#3F8CC0" strokeWidth={4} strokeLinecap="round" fill="none" opacity={0.7} />
      <path d="M130 70 Q148 100 130 132" fill="none" stroke="#3F8CC0" strokeWidth={4} strokeLinecap="round" />
      <circle cx={146} cy={90} r={10} fill="#fff" /><circle cx={148} cy={90} r={5.6} fill={INK} /><circle cx={150} cy={87.6} r={2} fill="#fff" />
      <path d="M168 104 Q176 108 174 116" fill="none" stroke="#2F6F9C" strokeWidth={3.4} strokeLinecap="round" />
      <circle cx={176} cy={56} r={5} fill="#fff" opacity={0.8} /><circle cx={160} cy={36} r={3.4} fill="#fff" opacity={0.8} />
    </g>
  );
}

export const CRITTERS: Record<string, () => ReactNode> = {
  jez: Jez, zaba: Zaba, kaca: Kaca, cebela: Cebela, muha: Muha, metulj: Metulj, mravlja: Mravlja, polz: Polz, dezevnik: Dezevnik, pajek: Pajek,
  gosenica: Gosenica, paglavec: Paglavec, riba: Riba,
};
