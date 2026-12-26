import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const SERVER = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // La CSP ammette solo file nostri: nessuna risorsa diventa un indirizzo data:.
  build: { outDir: 'dist', assetsInlineLimit: 0 },
  server: { proxy: { '/api': SERVER, '/salute': SERVER } },
})
