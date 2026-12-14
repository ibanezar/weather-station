import { ANIMALS, Animal } from './art';
import { Art, THING_IDS } from './art/art';
export function Gallery({ only }: { only?: string }) {
  const things = only === 'stvari';
  const ids = things ? THING_IDS : Object.keys(ANIMALS).filter((i) => !only || only.split(',').includes(i));
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(8, 150px)', gap: 8, padding: 8, background: '#DDEEF8', width: 1260 }}>
      {ids.map((id) => (
        <div key={id} data-id={id} style={{ background: '#fff', borderRadius: 12, position: 'relative' }}>
          {things ? <Art id={'t:' + id} size={150} /> : <Animal id={id} size={150} />}
          <span style={{ position: 'absolute', left: 6, top: 4, font: '11px sans-serif' }}>{id}</span>
        </div>
      ))}
    </div>
  );
}
