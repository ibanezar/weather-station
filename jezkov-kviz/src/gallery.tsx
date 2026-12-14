import { ANIMALS, Animal } from './art';
export function Gallery({ only }: { only?: string }) {
  const ids = Object.keys(ANIMALS).filter((i) => !only || only.split(',').includes(i));
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 200px)', gap: 8, padding: 8, background: '#E4F3E8', width: 1260 }}>
      {ids.map((id) => (
        <div key={id} data-id={id} style={{ background: '#fff', borderRadius: 12, position: 'relative' }}>
          <Animal id={id} size={200} />
          <span style={{ position: 'absolute', left: 6, top: 4, font: '12px sans-serif' }}>{id}</span>
        </div>
      ))}
    </div>
  );
}
