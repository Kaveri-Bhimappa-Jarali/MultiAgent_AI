import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  plugins: [react()],
  build: mode === 'docker-portal' ? { rollupOptions: { input: 'lab.html' } } : {},
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.SOC_VITE_API_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
        ws: true,
      },
    },
  },
}))
