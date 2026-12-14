import '@fontsource/nunito/latin-800.css';
import '@fontsource/nunito/latin-900.css';
import '@fontsource/nunito/latin-ext-800.css';
import '@fontsource/nunito/latin-ext-900.css';
import './styles.css';
import { createRoot } from 'react-dom/client';
import App from './App';
import { Gallery } from './gallery';

const params = new URLSearchParams(location.search);
const root = createRoot(document.getElementById('root')!);
if (import.meta.env.DEV && params.has('galerija')) root.render(<Gallery only={params.get('galerija') || undefined} />);
else root.render(<App />);
