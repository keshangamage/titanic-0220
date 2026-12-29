/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { previewTags } from './tools/preview-tags.ts';

export default defineConfig({
  // Relative base so the static build runs from any folder or sub-path.
  base: './',
  plugins: [react(), previewTags()],
  // Visits are counted on the public site only, never on this computer or another host.
  define: { __COUNT_VISITS__: JSON.stringify(process.env.VERCEL_ENV === 'production') },
  server: { port: 5220, strictPort: false },
  preview: { port: 4220, strictPort: false },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      output: {
        manualChunks(id: string) {
          if (id.includes('node_modules/three/')) return 'three';
          if (id.includes('node_modules/postprocessing') || id.includes('@react-three')) return 'r3f';
          if (id.includes('node_modules/react')) return 'react';
          return undefined;
        },
      },
    },
  },
  test: {
    include: ['tests/unit/**/*.test.ts'],
    environment: 'node',
  },
});
