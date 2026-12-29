import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

// 开发时把 /api 转发给 FastAPI，前端直接请求相对路径，不会遇到跨域问题。
const apiTarget = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000'

// 把 @media (prefers-reduced-motion: reduce) 改写成 [data-motion='reduce'] 选择器：
// 默认仍跟随系统（见 src/utils/motion.js），但访客可以在站内单独开启或关闭动效。
const motionSwitch = {
  postcssPlugin: 'motion-switch',
  AtRule: {
    media(atRule) {
      if (!atRule.params.includes('prefers-reduced-motion')) return
      if (atRule.params.replace(/\s/g, '') !== '(prefers-reduced-motion:reduce)') {
        throw atRule.error('只支持单独使用 @media (prefers-reduced-motion: reduce)')
      }
      atRule.walkAtRules(/keyframes$/, (inner) => {
        throw inner.error('@keyframes 请写在 prefers-reduced-motion 之外')
      })
      atRule.walkRules((rule) => {
        const root = ":root[data-motion='reduce']"
        rule.selectors = rule.selectors.map((selector) => {
          if (/^(:root|html)(?![\w-])/.test(selector)) {
            return selector.replace(/^(:root|html)/, root)
          }
          return selector.startsWith('::view-transition')
            ? root + selector
            : `${root} ${selector}`
        })
      })
      atRule.replaceWith(atRule.nodes)
    }
  }
}

export default defineConfig({
  plugins: [vue()],
  css: { postcss: { plugins: [motionSwitch] } },
  server: {
    port: 5173,
    proxy: {
      '/api': { target: apiTarget, changeOrigin: true }
    }
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['tests/setup.js'],
    include: ['tests/**/*.test.js'],
    restoreMocks: true
  }
})
