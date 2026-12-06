import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Read VITE_* variables from the repo-root .env, so the whole project
  // shares one env file.
  envDir: '..',
  server: { port: 5173, strictPort: true },
})
