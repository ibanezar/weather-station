import type { ReactNode } from 'react';
import { spikePath, INK, Shadow } from './parts';

/** Sličice predmetov in pojmov za vprašanja. Vsa besedila v sličicah so VELIKE TISKANE ČRKE. */

function Mleko(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={50} />
      <rect x={66} y={58} width={68} height={112} rx={14} fill="#FFFFFF" />
      <rect x={66} y={58} width={68} height={112} rx={14} fill="#DDEBF5" opacity={0.5} />
      <rect x={72} y={30} width={56} height={34} rx={9} fill="#FFFFFF" />
      <rect x={68} y={20} width={64} height={18} rx={8} fill="#5BA8D9" />
      <rect x={76} y={92} width={48} height={50} rx={10} fill="#5BA8D9" />
      <path d="M100 100 C 90 114 90 122 100 130 C 110 122 110 114 100 100Z" fill="#fff" />
      <path d="M142 150 q18 -4 24 8 q-6 12 -26 8Z" fill="#fff" />
      <ellipse cx={150} cy={170} rx={30} ry={6} fill="#fff" />
    </g>
  );
}
function Jajca(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <ellipse cx={100} cy={146} rx={70} ry={26} fill="#B58A4A" />
      <path d="M40 140 q20 -10 40 0 M96 136 q22 -8 44 2 M60 154 q30 8 70 0" stroke="#8A6A3A" strokeWidth={4} strokeLinecap="round" fill="none" />
      <ellipse cx={72} cy={112} rx={22} ry={29} fill="#FFF4DF" /><ellipse cx={66} cy={104} rx={6} ry={10} fill="#fff" opacity={0.7} />
      <ellipse cx={128} cy={112} rx={22} ry={29} fill="#F6DDB0" /><ellipse cx={122} cy={104} rx={6} ry={10} fill="#fff" opacity={0.6} />
      <ellipse cx={100} cy={122} rx={22} ry={29} fill="#FFFFFF" /><ellipse cx={94} cy={114} rx={6} ry={10} fill="#EAF1F5" />
      <path d="M30 150 Q100 188 170 150 Q160 176 100 180 Q40 176 30 150Z" fill="#A47A3E" />
    </g>
  );
}
function Volna(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <path d="M44 170 L150 70 M60 176 L168 84" stroke="#C9A06B" strokeWidth={6} strokeLinecap="round" />
      <circle cx={92} cy={112} r={52} fill="#8FB7E8" />
      <g fill="none" stroke="#6E9AD4" strokeWidth={4} strokeLinecap="round">
        <path d="M54 94 Q92 60 134 96 M46 114 Q92 82 140 120 M52 136 Q94 104 138 138 M66 152 Q96 128 124 152" />
      </g>
      <path d="M130 150 C 150 160 150 176 176 174" fill="none" stroke="#8FB7E8" strokeWidth={5} strokeLinecap="round" />
    </g>
  );
}
function Bodice(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <polygon points={spikePath(100, 150, 78, 10, 24, Math.PI, 2 * Math.PI)} fill="#7A5230" />
      <polygon points={spikePath(100, 152, 56, 8, 18, Math.PI, 2 * Math.PI)} fill="#B98550" />
      <path d="M22 150 L178 150 L170 168 L30 168Z" fill="#7A5230" />
    </g>
  );
}
function Med(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      <rect x={52} y={64} width={96} height={104} rx={22} fill="#F2B33A" />
      <rect x={52} y={64} width={96} height={30} rx={14} fill="#FFD166" />
      <rect x={60} y={40} width={80} height={30} rx={10} fill="#B5651D" />
      <rect x={66} y={98} width={68} height={48} rx={10} fill="#FFF6E5" />
      <text x={100} y={132} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={30} fill="#B5651D">MED</text>
      <path d="M148 86 q14 6 8 22 q-10 -4 -8 -22Z" fill="#F2B33A" />
    </g>
  );
}
function ZimaSpi(): ReactNode {
  const arm = 'M100 100 L100 40 M100 62 L86 50 M100 62 L114 50';
  return (
    <g>
      <g stroke="#7BBBE6" strokeWidth={7} strokeLinecap="round" fill="none">
        {[0, 60, 120, 180, 240, 300].map((a) => <path key={a} d={arm} transform={`rotate(${a} 100 100)`} />)}
      </g>
      <circle cx={100} cy={100} r={9} fill="#CFEAF6" />
      <text x={156} y={52} fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={30} fill="#5A5FC9">Z</text>
      <text x={172} y={34} fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={22} fill="#5A5FC9">Z</text>
      <text x={20} y={176} fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={22} fill="#5A5FC9">Z</text>
    </g>
  );
}
function Lesnik(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <path d="M96 40 q-8 -10 -24 -8 q4 16 24 18Z" fill="#6DBE62" />
      <ellipse cx={72} cy={120} rx={34} ry={42} fill="#C9904A" transform="rotate(-14 72 120)" />
      <path d="M44 100 Q72 70 100 96 Q96 112 72 112 Q50 114 44 100Z" fill="#8FBF5A" />
      <path d="M48 98 l8 -8 8 8 8 -8 8 8 8 -8 8 8" fill="none" stroke="#6DA043" strokeWidth={3} strokeLinejoin="round" />
      <ellipse cx={132} cy={136} rx={30} ry={36} fill="#B87E3A" transform="rotate(16 132 136)" />
      <ellipse cx={122} cy={124} rx={8} ry={14} fill="#E0B070" opacity={0.6} transform="rotate(16 122 124)" />
      <path d="M132 100 L132 90" stroke="#6B4A28" strokeWidth={5} strokeLinecap="round" />
    </g>
  );
}
function Noc(): ReactNode {
  const star = (x: number, y: number, s: number) => <path key={`${x}${y}`} d={`M${x} ${y - s} l${s * 0.3} ${s * 0.7} ${s * 0.7} ${s * 0.3} ${-s * 0.7} ${s * 0.3} ${-s * 0.3} ${s * 0.7} ${-s * 0.3} ${-s * 0.7} ${-s * 0.7} ${-s * 0.3} ${s * 0.7} ${-s * 0.3}z`} fill="#FFD166" />;
  return (
    <g>
      <circle cx={100} cy={100} r={84} fill="#3A4B8C" />
      <path d="M118 44 A 56 56 0 1 0 150 126 A 44 44 0 1 1 118 44Z" fill="#FFE9A0" />
      {star(60, 60, 12)}{star(150, 56, 9)}{star(160, 140, 11)}{star(48, 146, 8)}
    </g>
  );
}
function Rogovje(): ReactNode {
  return (
    <g>
      <g stroke="#E8D3A2" strokeWidth={11} strokeLinecap="round" fill="none">
        <path d="M70 150 C 60 110 52 80 40 44 M58 100 L30 90 M62 120 L88 96" />
        <path d="M130 150 C 140 110 148 80 160 44 M142 100 L170 90 M138 120 L112 96" />
      </g>
      <ellipse cx={100} cy={160} rx={36} ry={20} fill="#8E5B34" />
    </g>
  );
}
function Usesa(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={50} />
      <ellipse cx={74} cy={86} rx={20} ry={64} transform="rotate(-10 74 86)" fill="#C7AE96" />
      <ellipse cx={74} cy={90} rx={9} ry={48} transform="rotate(-10 74 86)" fill="#F2B3AA" />
      <ellipse cx={128} cy={86} rx={20} ry={64} transform="rotate(10 128 86)" fill="#B8997B" />
      <ellipse cx={128} cy={90} rx={9} ry={48} transform="rotate(10 128 86)" fill="#F2B3AA" />
      <ellipse cx={100} cy={166} rx={44} ry={12} fill="#C7AE96" />
    </g>
  );
}
function Rep(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      <path d="M40 168 C 20 120 56 60 120 44 C 168 34 184 70 150 104 C 120 134 90 148 40 168Z" fill="#E8742F" />
      <path d="M150 104 C 184 70 168 34 120 44 C 150 50 160 80 128 112Z" fill="#FFF8EC" />
      <path d="M52 150 C 48 120 70 90 100 74" fill="none" stroke="#F4A06B" strokeWidth={6} strokeLinecap="round" opacity={0.8} />
    </g>
  );
}
function Hisica(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <rect x={42} y={86} width={116} height={82} rx={6} fill="#F6E1BE" />
      <path d="M30 92 L100 36 L170 92Z" fill="#D9604F" />
      <rect x={86} y={118} width={28} height={50} rx={14} fill="#8A5A32" />
      <circle cx={108} cy={146} r={2.6} fill="#FFD166" />
      <rect x={52} y={104} width={24} height={24} rx={4} fill="#9CD3EE" /><path d="M64 104 V128 M52 116 H76" stroke="#fff" strokeWidth={3} />
      <rect x={124} y={104} width={24} height={24} rx={4} fill="#9CD3EE" /><path d="M136 104 V128 M124 116 H148" stroke="#fff" strokeWidth={3} />
      <rect x={128} y={42} width={16} height={30} fill="#B5453A" />
    </g>
  );
}
function Krtina(): ReactNode {
  return (
    <g>
      <rect x={0} y={150} width={200} height={50} fill="#8FBF5A" />
      <path d="M30 168 C 40 96 160 96 170 168Z" fill="#8A6A4A" />
      <path d="M52 168 C 62 120 138 120 148 168Z" fill="#755838" />
      <ellipse cx={100} cy={132} rx={20} ry={11} fill="#3B2A24" />
      <circle cx={46} cy={150} r={5} fill="#755838" /><circle cx={158} cy={146} r={6} fill="#8A6A4A" /><circle cx={170} cy={158} r={4} fill="#755838" />
    </g>
  );
}
function Mreza(): ReactNode {
  return (
    <g fill="none" stroke="#8FA3B0" strokeWidth={3} strokeLinecap="round">
      {[0, 30, 60, 90, 120, 150].map((a) => <path key={a} d="M100 14 L100 186" transform={`rotate(${a} 100 100)`} />)}
      {[22, 44, 66, 88].map((r) => <polygon key={r} points={spikePath(100, 100, r, 6, 0, 0, 2 * Math.PI)} />)}
      <circle cx={100} cy={100} r={5} fill="#8FA3B0" />
      <circle cx={158} cy={60} r={0} />
      <circle cx={34} cy={146} r={0} />
    </g>
  );
}
function Dolgo(): ReactNode {
  return (
    <g>
      <rect x={82} y={34} width={36} height={132} rx={18} fill="#F3C65C" />
      <circle cx={100} cy={70} r={8} fill="#B8742F" /><circle cx={100} cy={108} r={9} fill="#B8742F" /><circle cx={100} cy={144} r={7} fill="#B8742F" />
      <path d="M44 40 L44 168 M44 40 l-10 14 M44 40 l10 14 M44 168 l-10 -14 M44 168 l10 -14" stroke="#4F9D69" strokeWidth={6} strokeLinecap="round" fill="none" />
      <path d="M156 40 L156 168 M156 40 l-10 14 M156 40 l10 14 M156 168 l-10 -14 M156 168 l10 -14" stroke="#4F9D69" strokeWidth={6} strokeLinecap="round" fill="none" />
    </g>
  );
}
function Rilec(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={50} />
      <path d="M70 30 C 70 100 60 130 100 150 C 130 164 150 144 140 120 C 136 110 124 112 128 124" fill="none" stroke="#A3B1BC" strokeWidth={34} strokeLinecap="round" />
      <path d="M52 40 L88 40" stroke="#A3B1BC" strokeWidth={0} />
      <path d="M84 40 C 82 90 80 110 104 130" fill="none" stroke="#C0CBD3" strokeWidth={8} strokeLinecap="round" opacity={0.6} />
      <ellipse cx={128} cy={126} rx={6} ry={3} fill="#7C8993" />
    </g>
  );
}
function Crte(): ReactNode {
  return (
    <g>
      <clipPath id="crte-c"><circle cx={100} cy={100} r={72} /></clipPath>
      <circle cx={100} cy={100} r={72} fill="#FAF6EC" />
      <g clipPath="url(#crte-c)" stroke="#2F3338" strokeWidth={14} strokeLinecap="round">
        {[-80, -50, -20, 10, 40, 70, 100, 130].map((x) => <path key={x} d={`M${x + 60} 10 L${x} 190`} />)}
      </g>
    </g>
  );
}
function Grba(): ReactNode {
  return (
    <g>
      <rect x={0} y={150} width={200} height={50} fill="#F2D49B" />
      <path d="M20 150 C 40 110 70 110 90 100 C 100 60 150 60 160 100 C 170 130 180 140 190 150Z" fill="#D6A85E" />
      <path d="M96 100 C 104 74 140 74 150 100" fill="none" stroke="#E6C48A" strokeWidth={6} strokeLinecap="round" />
      <circle cx={170} cy={44} r={20} fill="#FFD166" />
    </g>
  );
}
function Vreca(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <path d="M52 80 C 40 130 52 168 100 168 C 148 168 160 130 148 80Z" fill="#C98F56" />
      <path d="M52 80 Q100 108 148 80 Q100 56 52 80Z" fill="#8A5A32" />
      <path d="M62 112 Q100 134 138 112" fill="none" stroke="#F0D7B4" strokeWidth={3.4} strokeDasharray="8 7" strokeLinecap="round" />
      <ellipse cx={86} cy={62} rx={8} ry={20} transform="rotate(-10 86 62)" fill="#B3763F" /><ellipse cx={86} cy={64} rx={3.6} ry={13} transform="rotate(-10 86 62)" fill="#F2B3AA" />
      <ellipse cx={116} cy={62} rx={8} ry={20} transform="rotate(10 116 62)" fill="#C98F56" /><ellipse cx={116} cy={64} rx={3.6} ry={13} transform="rotate(10 116 62)" fill="#F2B3AA" />
    </g>
  );
}
function Bambus(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={52} />
      {[56, 100, 144].map((x, i) => (
        <g key={x}>
          <rect x={x - 12} y={12 + i * 6} width={24} height={160 - i * 6} rx={9} fill={i === 1 ? '#7BB86A' : '#8FCB78'} />
          {[46, 84, 122].map((y) => <rect key={y} x={x - 14} y={y + i * 4} width={28} height={7} rx={3.5} fill="#4F9D69" />)}
        </g>
      ))}
      <path d="M68 60 q26 -14 42 -4 q-20 14 -42 4Z M112 96 q24 -10 40 2 q-20 12 -40 -2Z" fill="#4F9D69" />
    </g>
  );
}
function Vecji(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <circle cx={70} cy={112} r={58} fill="#5BA8D9" /><circle cx={70} cy={112} r={38} fill="#8CC8EA" opacity={0.6} />
      <circle cx={158} cy={146} r={22} fill="#F29E4C" />
      <path d="M100 40 L136 40 M126 30 L136 40 L126 50" stroke="#2F3E46" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" fill="none" />
    </g>
  );
}
function Visok(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={64} />
      <rect x={36} y={140} width={34} height={30} rx={8} fill="#8CC8EA" />
      <rect x={82} y={96} width={34} height={74} rx={8} fill="#5BA8D9" />
      <rect x={128} y={36} width={34} height={134} rx={8} fill="#3F8CC0" />
      <path d="M100 56 L100 20 M88 32 L100 20 L112 32" stroke="#F29E4C" strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" fill="none" opacity={0} />
      <path d="M145 28 L145 8 M135 18 L145 8 L155 18" stroke="#F29E4C" strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" fill="none" />
    </g>
  );
}
function Hitro(): ReactNode {
  return (
    <g strokeLinecap="round" fill="none">
      <path d="M20 66 L110 66 M10 100 L140 100 M30 134 L116 134" stroke="#5BA8D9" strokeWidth={10} />
      <path d="M118 52 L168 100 L118 148" stroke="#F29E4C" strokeWidth={16} strokeLinejoin="round" />
      <path d="M146 60 L186 100 L146 140" stroke="#FFD166" strokeWidth={10} strokeLinejoin="round" />
    </g>
  );
}
function Rog(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={50} />
      <path d="M56 170 C 60 110 90 50 140 20 C 146 70 130 130 144 170Z" fill="#EBDCB8" />
      <path d="M70 170 C 74 120 96 70 130 40" fill="none" stroke="#D5C294" strokeWidth={6} strokeLinecap="round" />
      <path d="M50 170 L150 170 L146 180 L54 180Z" fill="#8F9CA6" />
    </g>
  );
}
function Banana(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <path d="M30 70 C 40 150 120 186 176 120 C 150 134 100 136 70 100 C 58 86 56 70 56 56Z" fill="#FFD84D" />
      <path d="M30 70 C 38 128 90 170 150 150 C 100 150 60 110 50 66Z" fill="#F2BE22" />
      <path d="M56 56 L54 36 L68 34 L68 54Z" fill="#7A5A2A" />
      <circle cx={176} cy={120} r={4} fill="#7A5A2A" />
    </g>
  );
}
function NeLeti(): ReactNode {
  return (
    <g>
      <path d="M40 140 C 40 80 100 50 160 56 C 140 66 130 76 126 92 C 150 90 160 90 170 96 C 140 108 124 114 120 130 C 130 134 140 134 150 140 C 110 156 70 156 40 140Z" fill="#8FA3B0" />
      <circle cx={100} cy={100} r={78} fill="none" stroke="#D6453F" strokeWidth={14} />
      <path d="M44 156 L156 44" stroke="#D6453F" strokeWidth={14} strokeLinecap="round" />
    </g>
  );
}
function Oklep(): ReactNode {
  return (
    <g>
      <clipPath id="okl-c"><path d="M20 150 C 20 70 70 30 100 30 C 130 30 180 70 180 150Z" /></clipPath>
      <path d="M20 150 C 20 70 70 30 100 30 C 130 30 180 70 180 150Z" fill="#B58A4A" />
      <g clipPath="url(#okl-c)" fill="none" stroke="#8A6A3A" strokeWidth={5} strokeLinejoin="round">
        {[[100, 70], [64, 92], [136, 92], [100, 112], [48, 130], [152, 130], [82, 140], [118, 140]].map(([x, y]) => <polygon key={`${x}${y}`} points={spikePath(x, y, 20, 3, 0, 0, 2 * Math.PI)} />)}
      </g>
      <rect x={14} y={148} width={172} height={20} rx={10} fill="#F0DDB4" />
    </g>
  );
}
function Voda(): ReactNode {
  return (
    <g>
      <path d="M100 18 C 70 66 52 88 52 118 A 48 48 0 0 0 148 118 C 148 88 130 66 100 18Z" fill="#5BA8D9" />
      <path d="M76 116 A 26 26 0 0 0 96 148" fill="none" stroke="#fff" strokeWidth={7} strokeLinecap="round" opacity={0.7} />
      <path d="M0 176 q25 -12 50 0 t50 0 t50 0 t50 0" fill="none" stroke="#8CC8EA" strokeWidth={8} strokeLinecap="round" />
    </g>
  );
}
function Valovi(): ReactNode {
  return (
    <g fill="none" strokeLinecap="round">
      <path d="M0 110 q25 -26 50 0 t50 0 t50 0 t50 0" stroke="#5BA8D9" strokeWidth={14} />
      <path d="M0 148 q25 -26 50 0 t50 0 t50 0 t50 0" stroke="#8CC8EA" strokeWidth={12} />
      <path d="M0 184 q25 -26 50 0 t50 0 t50 0 t50 0" stroke="#5BA8D9" strokeWidth={10} opacity={0.6} />
      <g fill="#CFEAF6"><circle cx={70} cy={50} r={9} /><circle cx={100} cy={30} r={7} /><circle cx={130} cy={52} r={9} /><circle cx={100} cy={64} r={5} /></g>
    </g>
  );
}
function Biser(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <circle cx={100} cy={100} r={52} fill="#FBFAF6" />
      <circle cx={100} cy={100} r={52} fill="#E5EDF3" opacity={0.5} />
      <ellipse cx={80} cy={78} rx={16} ry={11} fill="#fff" transform="rotate(-30 80 78)" />
      <path d="M160 30 l4 10 10 4 -10 4 -4 10 -4 -10 -10 -4 10 -4z M36 150 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="#FFD166" />
    </g>
  );
}
function Klesce(): ReactNode {
  return (
    <g>
      <Shadow cx={100} rx={56} />
      <path d="M40 176 L40 120 C 20 90 24 40 70 28 C 60 56 76 78 100 84 C 124 78 140 56 130 28 C 176 40 180 90 160 120 L160 176Z" fill="#E0594A" opacity={0} />
      <path d="M60 176 C 40 130 30 80 54 38 C 70 60 90 70 100 100Z" fill="#E0594A" />
      <path d="M140 176 C 160 130 170 80 146 38 C 130 60 110 70 100 100Z" fill="#C94A3F" />
      <path d="M100 100 C 94 120 94 150 100 176 C 106 150 106 120 100 100Z" fill="#B53A30" />
    </g>
  );
}
function Okla(): ReactNode {
  return (
    <g>
      <path d="M62 24 C 30 70 34 130 80 168 C 70 124 78 72 90 40Z" fill="#F7F1E3" />
      <path d="M138 24 C 170 70 166 130 120 168 C 130 124 122 72 110 40Z" fill="#F7F1E3" />
      <path d="M62 24 C 50 50 44 80 46 110" fill="none" stroke="#E3D9C0" strokeWidth={5} strokeLinecap="round" />
      <path d="M138 24 C 150 50 156 80 154 110" fill="none" stroke="#E3D9C0" strokeWidth={5} strokeLinecap="round" />
    </g>
  );
}
function Postrani(): ReactNode {
  return (
    <g fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path d="M24 100 L176 100" stroke="#F29E4C" strokeWidth={14} />
      <path d="M52 66 L24 100 L52 134" stroke="#F29E4C" strokeWidth={14} />
      <path d="M148 66 L176 100 L148 134" stroke="#F29E4C" strokeWidth={14} />
    </g>
  );
}
function Zobje(): ReactNode {
  return (
    <g>
      <path d="M20 70 Q100 20 180 70 Q170 150 100 168 Q30 150 20 70Z" fill="#C94A3F" />
      <path d="M32 74 L44 106 L56 76 L68 110 L80 78 L92 114 L104 78 L116 114 L128 78 L140 110 L152 76 L164 106 L168 74Z" fill="#fff" />
      <path d="M40 130 L52 106 L64 134 L76 108 L88 138 L100 112 L112 138 L124 108 L136 134 L148 106 L160 128Z" fill="#fff" />
    </g>
  );
}
function Skrge(): ReactNode {
  return (
    <g>
      <path d="M180 100 C 160 40 80 30 30 90 C 20 100 20 100 30 110 C 80 170 160 160 180 100Z" fill="#5BA8D9" />
      <path d="M92 60 C 74 80 74 120 92 140" fill="none" stroke="#D6453F" strokeWidth={8} strokeLinecap="round" />
      <path d="M106 64 C 90 84 90 116 106 136" fill="none" stroke="#D6453F" strokeWidth={8} strokeLinecap="round" />
      <path d="M120 70 C 106 88 106 112 120 130" fill="none" stroke="#D6453F" strokeWidth={8} strokeLinecap="round" />
      <circle cx={52} cy={92} r={9} fill="#fff" /><circle cx={50} cy={92} r={4.6} fill={INK} />
    </g>
  );
}
function Nos(): ReactNode {
  return (
    <g>
      <path d="M100 30 C 94 80 70 110 66 128 C 58 156 142 156 134 128 C 130 110 106 80 100 30Z" fill="#F4B19A" />
      <ellipse cx={84} cy={142} rx={9} ry={6} fill="#C9736F" /><ellipse cx={116} cy={142} rx={9} ry={6} fill="#C9736F" />
      <path d="M82 84 C 90 100 92 110 88 124" fill="none" stroke="#E8967F" strokeWidth={5} strokeLinecap="round" />
    </g>
  );
}
function Led(): ReactNode {
  return (
    <g>
      <rect width={200} height={200} fill="#DCEEF7" />
      <path d="M0 150 Q50 132 100 146 Q150 132 200 150 V200 H0Z" fill="#8CC8EA" />
      <path d="M20 160 L50 110 L90 126 L132 94 L176 150 L180 168 L20 172Z" fill="#F4FAFD" />
      <path d="M50 110 L90 126 L74 168 L28 168Z" fill="#CFE6F2" opacity={0.7} />
      <path d="M132 94 L176 150 L150 168 L120 140Z" fill="#CFE6F2" opacity={0.7} />
      <path d="M40 172 l6 14 6 -14 M110 172 l6 18 6 -18" fill="#CFE6F2" />
      <circle cx={162} cy={36} r={16} fill="#FFE9A0" />
    </g>
  );
}
function Puscava(): ReactNode {
  return (
    <g>
      <rect width={200} height={200} fill="#FDEBC8" />
      <circle cx={150} cy={50} r={26} fill="#FFD166" />
      <path d="M0 140 C 40 100 90 110 120 130 C 150 150 180 120 200 126 V200 H0Z" fill="#F2C474" />
      <path d="M0 166 C 50 140 110 150 200 160 V200 H0Z" fill="#E6AE5A" />
      <rect x={52} y={86} width={16} height={70} rx={8} fill="#4F9D69" />
      <path d="M52 112 H40 a8 8 0 0 1 -8 -8 V92 a7 7 0 0 1 14 0 V104 H52 M68 124 H80 a8 8 0 0 0 8 -8 V100 a7 7 0 0 0 -14 0 V116 H68" fill="none" stroke="#4F9D69" strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" />
    </g>
  );
}
function Dzungla(): ReactNode {
  return (
    <g>
      <rect width={200} height={200} fill="#CFEBC4" />
      <path d="M100 200 C 100 130 90 90 40 56 C 30 100 50 140 100 160Z" fill="#4F9D69" />
      <path d="M100 200 C 100 120 120 70 170 40 C 180 90 150 140 100 164Z" fill="#6DBE62" />
      <path d="M100 200 C 96 130 98 80 100 24 C 120 70 122 140 100 190Z" fill="#3F8F5A" />
      <path d="M100 190 L100 40 M100 150 L56 94 M100 130 L150 70" stroke="#2F6B43" strokeWidth={3.4} strokeLinecap="round" fill="none" opacity={0.6} />
      <circle cx={36} cy={150} r={14} fill="#F2706A" /><circle cx={36} cy={150} r={5.6} fill="#FFD166" />
      <circle cx={168} cy={156} r={11} fill="#F29E4C" /><circle cx={168} cy={156} r={4.4} fill="#FFD166" />
    </g>
  );
}

export const THINGS: Record<string, () => ReactNode> = {
  mleko: Mleko, jajca: Jajca, volna: Volna, bodice: Bodice, med: Med, 'zima-spi': ZimaSpi, lesnik: Lesnik, noc: Noc, rogovje: Rogovje, usesa: Usesa,
  rep: Rep, hisica: Hisica, krtina: Krtina, mreza: Mreza, dolgo: Dolgo, rilec: Rilec, crte: Crte, grba: Grba, vreca: Vreca, bambus: Bambus,
  vecji: Vecji, visok: Visok, hitro: Hitro, rog: Rog, banana: Banana, 'ne-leti': NeLeti, oklep: Oklep, voda: Voda, valovi: Valovi, biser: Biser,
  klesce: Klesce, okla: Okla, postrani: Postrani, zobje: Zobje, skrge: Skrge, nos: Nos, led: Led, puscava: Puscava, dzungla: Dzungla,
};

/** Govorni oblaček z zvokom, zapisanim z VELIKIMI črkami (brez zvoka v aplikaciji). */
export function Bubble({ text }: { text: string }) {
  const t = text.toLocaleUpperCase('sl-SI');
  const size = t.length <= 6 ? 40 : t.length <= 9 ? 33 : 27;
  return (
    <g>
      <path d="M100 34 C 160 34 188 58 188 92 C 188 126 160 148 100 148 C 92 148 86 148 80 147 L52 172 L58 140 C 36 130 12 114 12 92 C 12 58 40 34 100 34Z" fill="#FFFFFF" />
      <path d="M100 42 C 154 42 180 62 180 92 C 180 122 154 140 100 140" fill="none" stroke="#FFD166" strokeWidth={6} strokeLinecap="round" opacity={0.7} />
      <text x={100} y={92 + size * 0.36} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={size} fill="#F29E4C">{t}</text>
    </g>
  );
}

/** Število pik (za številke: odgovor je število pik, ne črke). */
export function Dots({ n }: { n: number }) {
  const cols = n <= 3 ? n : n <= 4 ? 2 : n <= 6 ? 3 : n <= 8 ? 4 : 5;
  const rows = Math.ceil(n / cols);
  const gap = Math.min(52, 150 / Math.max(cols, rows));
  const r = gap * 0.36;
  const w = (cols - 1) * gap, h = (rows - 1) * gap;
  const dots: ReactNode[] = [];
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / cols);
    const inRow = row === rows - 1 ? n - row * cols : cols;
    const col = i % cols;
    const x = 100 - ((inRow - 1) * gap) / 2 + col * gap;
    const y = 100 - h / 2 + row * gap;
    dots.push(<circle key={i} cx={x} cy={y} r={r} fill={['#F29E4C', '#5BA8D9', '#4F9D69', '#E8776F'][i % 4]} />);
  }
  void w;
  return <g>{dots}</g>;
}
