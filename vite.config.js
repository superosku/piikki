import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  root: 'frontend',
  plugins: [react()],
  build: {
    outDir: '../build',
    emptyOutDir: true
  },
  define: {
    API_URL: JSON.stringify(process.env.API_URL || '')
  },
  server: {
    port: 8080
  }
});
