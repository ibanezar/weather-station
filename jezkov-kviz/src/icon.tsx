import { Pik } from './art/pik';

/** Samo za razvoj: ikona aplikacije (zelen krog, PIK). pad = odstotek roba za »maskable« ikono. */
export function IconPage({ pad }: { pad: number }) {
  return (
    <div id="ikona" style={{ position: 'fixed', inset: 0, background: '#4F9D69', display: 'grid', placeItems: 'center' }}>
      <svg viewBox="0 16 200 200" style={{ width: `${100 - pad * 2}%`, height: `${100 - pad * 2}%` }} aria-hidden="true">
        <Pik pose="plain" />
      </svg>
    </div>
  );
}
