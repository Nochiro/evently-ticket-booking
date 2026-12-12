import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    strictPort: true,
    proxy: {
      '/api': 'http://backend:8000',
      '/health': 'http://backend:8000',
    },
  },
  test: {
    environment: 'jsdom',
    // Bound jsdom CPU/memory use on Docker Desktop and CI without relaxing timeouts.
    maxWorkers: 2,
    setupFiles: ['./src/test-setup.ts'],
    restoreMocks: true,
  },
})
