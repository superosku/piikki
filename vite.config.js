import { defineConfig } from 'vite';

export default defineConfig({
  root: 'frontend',
  build: {
    outDir: '../build',
    emptyOutDir: true
  },
  // React 15 doesn't have the newer JSX functions
  oxc: {
    jsx: { runtime: 'classic' }
  },
  define: {
    API_URL: JSON.stringify(process.env.API_URL || '')
  },
  server: {
    port: 8080
  }
});
