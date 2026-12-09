import { resolve } from 'node:path';
import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

const backend = 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [svelte()],
  build: {
    rollupOptions: {
      input: {
        lab: resolve(import.meta.dirname, 'index.html'),
        project: resolve(import.meta.dirname, 'about/index.html'),
      },
    },
  },
  server: { proxy: { '/api': backend, '/docs': backend, '/openapi.json': backend } },
});
