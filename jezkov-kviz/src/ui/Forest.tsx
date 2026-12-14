import type { ReactNode } from 'react';

/** Topel gozd s plastmi hribov in dreves (lastna SVG ilustracija, ploski slog). */
function round(x: number, base: number, h: number, c: string, c2: string): ReactNode {
  return (
    <g key={`r${x}${base}`}>
      <rect x={x - 5} y={base - h * 0.45} width={10} height={h * 0.5} rx={4} fill="#8A5A32" opacity={0.85} />
      <circle cx={x} cy={base - h * 0.62} r={h * 0.36} fill={c} />
      <circle cx={x - h * 0.2} cy={base - h * 0.48} r={h * 0.26} fill={c2} />
      <circle cx={x + h * 0.22} cy={base - h * 0.5} r={h * 0.24} fill={c} />
    </g>
  );
}
function pine(x: number, base: number, h: number, c: string, c2: string): ReactNode {
  const w = h * 0.34;
  return (
    <g key={`p${x}${base}`}>
      <rect x={x - 4} y={base - h * 0.18} width={8} height={h * 0.2} rx={3} fill="#8A5A32" opacity={0.85} />
      <path d={`M${x} ${base - h} L${x + w * 0.62} ${base - h * 0.55} H${x - w * 0.62}Z`} fill={c2} />
      <path d={`M${x} ${base - h * 0.78} L${x + w * 0.85} ${base - h * 0.32} H${x - w * 0.85}Z`} fill={c} />
      <path d={`M${x} ${base - h * 0.52} L${x + w} ${base - h * 0.1} H${x - w}Z`} fill={c2} />
    </g>
  );
}

export function Forest({ night = false }: { night?: boolean }) {
  const far: ReactNode[] = [];
  const mid: ReactNode[] = [];
  const near: ReactNode[] = [];
  for (let i = 0; i < 12; i++) far.push(i % 3 === 1 ? round(40 + i * 86, 470, 120, '#A9D3B3', '#B9DDC0') : pine(40 + i * 86, 470, 140, '#A3CFAE', '#B3D9BC'));
  for (let i = 0; i < 9; i++) mid.push(i % 2 ? round(20 + i * 124, 560, 190, '#6FB383', '#82C294') : pine(20 + i * 124, 560, 220, '#5FA876', '#74B887'));
  for (let i = 0; i < 6; i++) near.push(i % 2 ? pine(70 + i * 190, 700, 300, '#3F8A5C', '#4E9C6C') : round(70 + i * 190, 700, 260, '#4C9A66', '#5CAC76'));
  return (
    <svg className="forest" viewBox="0 0 1000 700" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#FFF1CC" />
          <stop offset="0.55" stopColor="#FFF6E5" />
          <stop offset="1" stopColor="#FDEBD0" />
        </linearGradient>
      </defs>
      <rect width="1000" height="700" fill="url(#sky)" />
      <circle cx="820" cy="120" r="150" fill="#FFD166" opacity="0.16" />
      <circle cx="820" cy="120" r="92" fill="#FFD166" opacity="0.32" />
      <circle cx="820" cy="120" r="52" fill="#FFD166" opacity="0.9" />
      <g fill="#fff" opacity="0.85">
        <ellipse cx="170" cy="130" rx="86" ry="22" /><ellipse cx="220" cy="112" rx="52" ry="22" /><ellipse cx="130" cy="120" rx="44" ry="18" />
        <ellipse cx="560" cy="190" rx="70" ry="18" /><ellipse cx="600" cy="174" rx="42" ry="18" />
        <ellipse cx="940" cy="250" rx="66" ry="16" />
      </g>
      <path d="M0 400 C 140 330 260 340 380 390 C 500 440 640 330 780 360 C 880 380 940 410 1000 380 V700 H0Z" fill="#D7EBD6" />
      {far}
      <path d="M0 500 C 120 440 250 450 360 490 C 480 530 600 450 740 470 C 860 490 930 520 1000 480 V700 H0Z" fill="#B5DCB9" />
      {mid}
      <path d="M0 590 C 140 540 280 560 400 600 C 520 640 660 560 800 580 C 900 592 960 620 1000 600 V700 H0Z" fill="#8CC79A" />
      <path d="M0 650 C 160 610 320 630 470 660 C 620 690 800 620 1000 650 V700 H0Z" fill="#5FAE75" />
      {near}
      <path d="M0 690 C 200 660 400 680 560 692 C 760 704 900 670 1000 686 V700 H0Z" fill="#4C9A66" />
      {night && (
        <g>
          <rect width="1000" height="700" fill="#3D4F9C" style={{ mixBlendMode: 'multiply' }} />
          <circle cx="820" cy="120" r="120" fill="#FFF3C4" opacity="0.1" />
          <circle cx="820" cy="120" r="76" fill="#FFF3C4" opacity="0.2" />
          <circle cx="820" cy="120" r="50" fill="#FFF6D6" />
          <circle cx="806" cy="108" r="9" fill="#F2E6B0" /><circle cx="836" cy="134" r="6" fill="#F2E6B0" /><circle cx="822" cy="140" r="4" fill="#F2E6B0" />
          <g fill="#FFF6D6">
            {[[90, 70, 4], [210, 150, 3], [330, 60, 4.5], [450, 130, 3], [560, 56, 3.4], [660, 170, 4], [700, 70, 3], [940, 190, 3.6], [140, 250, 3], [400, 240, 3.2], [960, 60, 3]].map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} />)}
          </g>
        </g>
      )}
      <g>
        <ellipse cx="90" cy="684" rx="10" ry="7" fill="#fff" /><rect x="86" y="684" width="8" height="12" rx="3" fill="#F6E1BE" /><path d="M78 684 a12 9 0 0 1 24 0Z" fill="#E8574A" />
        <ellipse cx="930" cy="690" rx="9" ry="6" fill="#fff" /><path d="M922 690 a10 8 0 0 1 20 0Z" fill="#F29E4C" /><rect x="926" y="690" width="8" height="10" rx="3" fill="#F6E1BE" />
      </g>
    </svg>
  );
}
