import { Eye, Blush, Shadow, spikePath, INK } from './parts';

export type PikPose = 'greet' | 'think' | 'happy' | 'plain' | 'sleep';

const SPINE = '#7A5230';
const SPINE_L = '#9C6B3F';
const SPINE_T = '#B98550';
const FACE = '#F6D9AE';
const FACE_D = '#E8BF8A';
const SNOUT = '#FCEBCF';
const SCARF = '#F29E4C';
const SCARF_D = '#D9822E';

/** Izviren ježek PIK (spredaj, ploski slog). `plain` = navaden ježek brez šala in lista (za kviz). */
export function Pik({ pose = 'greet' }: { pose?: PikPose }) {
  const happy = pose === 'happy';
  const think = pose === 'think';
  const greet = pose === 'greet';
  const plain = pose === 'plain';
  const sleep = pose === 'sleep';
  const lift = happy ? -9 : 0;

  return (
    <g>
      <Shadow cx={100} cy={190} rx={happy ? 40 : 54} />
      <g transform={`translate(0 ${lift})`}>
        {/* bodice (zadaj) */}
        <ellipse cx={100} cy={142} rx={72} ry={46} fill={SPINE} />
        <polygon points={spikePath(100, 130, 82, 12, 13)} fill={SPINE} />
        <polygon points={spikePath(100, 132, 70, 11, 11)} fill={SPINE_L} />
        <polygon points={spikePath(100, 134, 56, 9, 9)} fill={SPINE_T} opacity={0.55} />

        {/* noge */}
        <ellipse cx={76} cy={184} rx={16} ry={8.5} fill={FACE_D} />
        <ellipse cx={124} cy={184} rx={16} ry={8.5} fill={FACE_D} />

        {/* ušesa */}
        <circle cx={58} cy={112} r={11} fill={FACE_D} />
        <circle cx={142} cy={112} r={11} fill={FACE_D} />
        <circle cx={58} cy={112} r={5.5} fill="#F2A99C" />
        <circle cx={142} cy={112} r={5.5} fill="#F2A99C" />

        {/* obraz */}
        <ellipse cx={100} cy={140} rx={50} ry={42} fill={FACE} />
        <ellipse cx={100} cy={152} rx={26} ry={20} fill={SNOUT} />

        {/* šal */}
        {!plain && (
          <g>
            <path d="M62 170 Q100 196 138 170" fill="none" stroke={SCARF} strokeWidth={13} strokeLinecap="round" />
            <path d="M70 176 Q100 193 130 176" fill="none" stroke={SCARF_D} strokeWidth={3} strokeLinecap="round" opacity={0.5} />
            <rect x={126} y={170} width={13} height={24} rx={6} fill={SCARF} transform="rotate(-14 132 172)" />
          </g>
        )}

        {/* list na glavi */}
        {!plain && (
          <g transform="translate(112 58) rotate(24)">
            <path d="M0 0 C 14 -16 34 -12 38 4 C 22 18 4 14 0 0 Z" fill="#4F9D69" />
            <path d="M2 2 C 14 0 26 -2 36 3" fill="none" stroke="#3A7F52" strokeWidth={2.2} strokeLinecap="round" />
          </g>
        )}

        {/* oči */}
        {sleep ? (
          <g fill="none" stroke={INK} strokeWidth={4.2} strokeLinecap="round">
            <path d="M72 134 Q81 144 90 134" />
            <path d="M110 134 Q119 144 128 134" />
          </g>
        ) : happy ? (
          <g fill="none" stroke={INK} strokeWidth={4.2} strokeLinecap="round">
            <path d="M72 136 Q81 125 90 136" />
            <path d="M110 136 Q119 125 128 136" />
          </g>
        ) : think ? (
          <g>
            <circle cx={81} cy={136} r={8} fill="#fff" />
            <circle cx={119} cy={136} r={8} fill="#fff" />
            <circle cx={84} cy={133} r={4.6} fill={INK} />
            <circle cx={122} cy={133} r={4.6} fill={INK} />
            <circle cx={85.5} cy={131.5} r={1.5} fill="#fff" />
            <circle cx={123.5} cy={131.5} r={1.5} fill="#fff" />
            <path d="M70 122 Q80 117 90 121" fill="none" stroke={SPINE} strokeWidth={3.2} strokeLinecap="round" />
            <path d="M110 118 Q121 112 130 118" fill="none" stroke={SPINE} strokeWidth={3.2} strokeLinecap="round" />
          </g>
        ) : (
          <g>
            <Eye x={81} y={136} r={6.4} />
            <Eye x={119} y={136} r={6.4} />
          </g>
        )}
        <Blush x={68} y={150} r={5.5} />
        <Blush x={132} y={150} r={5.5} />

        {/* smrček in usta */}
        <ellipse cx={100} cy={147} rx={7.5} ry={5.8} fill="#3B2A24" />
        <ellipse cx={98} cy={145.2} rx={2.4} ry={1.5} fill="#fff" opacity={0.6} />
        {sleep ? (
          <path d="M93 160 Q100 165 107 160" fill="none" stroke="#3B2A24" strokeWidth={3} strokeLinecap="round" />
        ) : happy || greet ? (
          <path d="M88 157 Q100 175 112 157 Z" fill="#B24A4A" stroke="#B24A4A" strokeWidth={2} strokeLinejoin="round" />
        ) : think ? (
          <path d="M92 160 Q100 156 108 161" fill="none" stroke="#3B2A24" strokeWidth={3} strokeLinecap="round" />
        ) : (
          <path d="M90 157 Q100 168 110 157" fill="none" stroke="#3B2A24" strokeWidth={3.2} strokeLinecap="round" />
        )}

        {/* roke */}
        {greet && (
          <g>
            <path d="M138 158 Q158 140 160 112" fill="none" stroke={FACE_D} strokeWidth={15} strokeLinecap="round" />
            <circle cx={160} cy={108} r={10} fill={FACE_D} />
            <path d="M52 160 Q44 172 50 182" fill="none" stroke={FACE_D} strokeWidth={14} strokeLinecap="round" />
            <path d="M150 90 Q160 84 170 90 M154 78 Q164 70 176 76" fill="none" stroke={SCARF} strokeWidth={3.5} strokeLinecap="round" />
          </g>
        )}
        {think && (
          <g>
            <path d="M138 164 Q150 170 148 184" fill="none" stroke={FACE_D} strokeWidth={14} strokeLinecap="round" />
            <path d="M60 164 Q70 176 92 168" fill="none" stroke={FACE_D} strokeWidth={14} strokeLinecap="round" />
            <circle cx={94} cy={168} r={8.5} fill={FACE_D} />
            <circle cx={150} cy={64} r={3.6} fill="#5BA8D9" />
            <circle cx={164} cy={46} r={5.5} fill="#5BA8D9" />
            <circle cx={182} cy={24} r={8.5} fill="#5BA8D9" />
          </g>
        )}
        {happy && (
          <g>
            <path d="M138 156 Q160 146 164 118" fill="none" stroke={FACE_D} strokeWidth={15} strokeLinecap="round" />
            <circle cx={164} cy={114} r={10} fill={FACE_D} />
            <path d="M62 156 Q40 146 36 118" fill="none" stroke={FACE_D} strokeWidth={15} strokeLinecap="round" />
            <circle cx={36} cy={114} r={10} fill={FACE_D} />
          </g>
        )}
        {sleep && (
          <g>
            <path d="M52 162 Q44 174 52 184" fill="none" stroke={FACE_D} strokeWidth={13} strokeLinecap="round" />
            <path d="M148 162 Q156 174 148 184" fill="none" stroke={FACE_D} strokeWidth={13} strokeLinecap="round" />
            <g fill="none" stroke="#5BA8D9" strokeWidth={5} strokeLinecap="round" strokeLinejoin="round">
              <path d="M142 70 h14 l-14 16 h14" />
              <path d="M162 44 h10 l-10 12 h10" />
              <path d="M180 22 h7 l-7 8 h7" />
            </g>
          </g>
        )}
        {plain && (
          <g>
            <path d="M52 162 Q44 174 52 184" fill="none" stroke={FACE_D} strokeWidth={13} strokeLinecap="round" />
            <path d="M148 162 Q156 174 148 184" fill="none" stroke={FACE_D} strokeWidth={13} strokeLinecap="round" />
          </g>
        )}
        {(pose === 'think' || pose === 'greet' || plain) && null}
      </g>
      {happy && (
        <g fill="#FFD166">
          <path d="M26 56 l4 9 9 4 -9 4 -4 9 -4 -9 -9 -4 9 -4z" />
          <path d="M172 52 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" />
          <path d="M100 18 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" />
        </g>
      )}
    </g>
  );
}
