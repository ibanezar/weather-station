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
  window.addEventListener('load', () => { navigator.serviceWorker.register('./sw.js').catch(() => { /* brez SW stran še vedno deluje */ }); });
}
