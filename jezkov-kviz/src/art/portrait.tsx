import { PEOPLE, type Who } from '../data/family';
import { usePortraits } from '../ui/Lock';

/** Portret družinskega člana v krogu. Slika je odšifrirana šele po vnosu gesla (glej ui/Lock.tsx) in leži čez
 *  barvni krog z začetnico, zato brez nje (zaklenjeno, ni datoteke) ostane lep rezervni prikaz. */
export function Portrait({ who }: { who: Who }) {
  const p = PEOPLE[who];
  const href = usePortraits()[who];
  return (
    <g>
      <clipPath id={`pc-${who}`}><circle cx={100} cy={100} r={90} /></clipPath>
      <circle cx={100} cy={100} r={92} fill={p.color} />
      <circle cx={100} cy={100} r={84} fill={p.tint} />
      <text x={100} y={132} textAnchor="middle" fontFamily="Nunito, sans-serif" fontWeight={900} fontSize={96} fill={p.color}>{p.letter}</text>
      {href && <g clipPath={`url(#pc-${who})`}><image href={href} x={18} y={30} width={164} height={164} preserveAspectRatio="xMidYMax meet" /></g>}
      <circle cx={100} cy={100} r={90} fill="none" stroke={p.color} strokeWidth={6} />
    </g>
  );
}
