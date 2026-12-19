import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// wapl 的个人博客前端（Vue 3 + Vite）
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    // 开发时把 /api 开头的请求转发给 FastAPI 后端（localhost:8000），
    // 这样前端代码里直接写 fetch('/api/xxx') 即可，也不会遇到跨域问题。
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true
      }
    }
  }
})
