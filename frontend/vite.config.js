import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const devProxyTarget = process.env.VITE_DEV_PROXY_TARGET || 'http://localhost:8000'

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  esbuild: {
    // Remove debug artifacts from production bundles.
    drop: mode === 'production' ? ['console', 'debugger'] : [],
  },
  build: {
    minify: 'esbuild',
    sourcemap: false,
    cssMinify: true,
    target: 'es2020',
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom'],
          'app-vendor': ['axios', 'lucide-react'],
        },
      },
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: devProxyTarget,
        changeOrigin: true,
      },
      '/emails': {
        target: devProxyTarget,
        changeOrigin: true,
      },
      '/llm': {
        target: devProxyTarget,
        changeOrigin: true,
      },
      '/smartsheet': {
        target: devProxyTarget,
        changeOrigin: true,
      },
      '/dashboard': {
        target: devProxyTarget,
        changeOrigin: true,
      },
      '/health': {
        target: devProxyTarget,
        changeOrigin: true,
      },
    }
  }
}))
