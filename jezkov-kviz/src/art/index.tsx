import type { ReactNode } from 'react';
import { MAMMALS } from './mammals';
import { BIRDS } from './birds';
import { CRITTERS } from './critters';
import { SEA } from './sea';
import { Svg } from './parts';
import { HERO_ANIMALS } from './things3';

export const ANIMALS: Record<string, () => ReactNode> = { ...MAMMALS, ...BIRDS, ...CRITTERS, ...SEA, ...HERO_ANIMALS };

export function Animal({ id, size, title }: { id: string; size?: number | string; title?: string }) {
  const draw = ANIMALS[id];
  return <Svg size={size} title={title}>{draw ? draw() : null}</Svg>;
}
