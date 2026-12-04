import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

/**
 * Vite 開發伺服器與建置設定
 * - 將所有 /api 與 /health 請求反向代理至 FastAPI 後端 (http://127.0.0.1:8000)
 * - 允許所有外部 Host Header（支援 Cloudflare Tunnel *.trycloudflare.com 連線）
 */
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    allowedHosts: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/health': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
