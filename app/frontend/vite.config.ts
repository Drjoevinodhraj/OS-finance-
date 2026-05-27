import react from '@vitejs/plugin-react'
import path from 'path'
import { defineConfig } from 'vite'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/quantwise': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/language-models': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/ollama': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/flows': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/storage': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api-keys': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/thirdfi': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/backtest': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/finllm': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/optimize': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/quant': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/workflow': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/defi-intelligence': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/europe': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
    },
  },
})
