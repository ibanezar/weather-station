import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  // Relativna pot: gradnja deluje iz katere koli podmape.
  base: './',
  plugins: [react()],
  build: { target: 'es2022', sourcemap: false },
});
