import '@fontsource/nunito/latin-800.css';
import '@fontsource/nunito/latin-900.css';
import '@fontsource/nunito/latin-ext-800.css';
import '@fontsource/nunito/latin-ext-900.css';
import './styles.css';
import { createRoot } from 'react-dom/client';
import App from './App';
import { Gallery } from './gallery';
import { IconPage } from './icon';
import { LockGate } from './ui/Lock';

const params = new URLSearchParams(location.search);
const root = createRoot(document.getElementById('root')!);
if (import.meta.env.DEV && params.has('galerija')) root.render(<Gallery only={params.get('galerija') || undefined} />);
else if (import.meta.env.DEV && params.has('ikona')) root.render(<IconPage pad={+(params.get('ikona') || 0)} />);
else root.render(<LockGate><App /></LockGate>);

// Delovanje brez povezave: service worker (samo v gradnji, ne v razvoju).
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  // Cloudflare hrani .js eno leto, zato bi navaden ./sw.js na napravi lahko za vedno ostal star. Vsebino preberemo mimo
  // predpomnilnikov (enkraten naslov), nato registriramo naslov z oznako različice: nova oznaka = nova datoteka = posodobitev.
  const update = async () => {
    try {
      const src = await (await fetch(`./sw.js?t=${Date.now()}`, { cache: 'no-store' })).text();
      const v = /const CACHE = "jezkov-kviz-([0-9a-f]+)"/.exec(src)?.[1];
      if (v) await navigator.serviceWorker.register(`./sw.js?v=${v}`);
    } catch { /* brez povezave: ostane zadnja shranjena različica */ }
  };
  window.addEventListener('load', () => { void update(); });
}
