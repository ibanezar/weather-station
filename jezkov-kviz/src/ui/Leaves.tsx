export type LeafState = 'todo' | 'now' | 'done';

export function Leaf({ state }: { state: LeafState }) {
  const fill = state === 'done' ? '#4F9D69' : state === 'now' ? '#FFD166' : '#EADFC6';
  return (
    <svg className={`leaf leaf-${state}`} viewBox="0 0 44 52" aria-hidden="true" focusable="false">
      <path d="M22 3 C 40 15 44 37 22 49 C 0 37 4 15 22 3Z" fill={fill} />
      <path d="M22 12 V 46" stroke={state === 'done' ? '#35764D' : '#D4C6A4'} strokeWidth={2.6} strokeLinecap="round" />
      <path d="M22 26 L12 20 M22 34 L33 27 M22 20 L31 14" stroke={state === 'done' ? '#35764D' : '#D4C6A4'} strokeWidth={2} strokeLinecap="round" fill="none" opacity={0.8} />
    </svg>
  );
}

/** Napredek: 5 listov, brez odštevanja časa. */
export function Leaves({ done, now, total = 5 }: { done: number; now: number; total?: number }) {
  return (
    <div className="leaves" role="img" aria-label={`${done} / ${total}`}>
      {Array.from({ length: total }, (_, i) => (
        <Leaf key={i} state={i < done ? 'done' : i === now ? 'now' : 'todo'} />
      ))}
    </div>
  );
}
