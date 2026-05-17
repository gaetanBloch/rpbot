import { defineConfig } from 'vite';
import { resolve } from 'path';

export default defineConfig({
  root: resolve(__dirname),
  base: '/guide/',
  build: {
    outDir: resolve(__dirname, 'dist'),
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    proxy: {
      // Proxy API calls to the RPBot backend
      '/health': 'http://localhost:8888',
      '/v1': 'http://localhost:8888',
      '/characters': 'http://localhost:8888',
      '/lore': 'http://localhost:8888',
      '/system-prompts': 'http://localhost:8888',
      // Proxy the vanilla app (served from FastAPI)
      '/ui': 'http://localhost:8888',
    },
  },
  css: {
    preprocessorOptions: {
      scss: {
        api: 'modern-compiler',
      },
    },
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      '@shared': resolve(__dirname, '../../../shared'),
    },
  },
});
