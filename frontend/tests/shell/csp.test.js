import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const read = (path) => readFileSync(path, 'utf8').replace(/\r\n/g, '\n')

describe('内容安全策略', () => {
  // 改了 index.html 里的内联脚本，就要更新 nginx 里的哈希，否则线上会被浏览器拦下。
  it('放行 index.html 里的内联脚本', () => {
    const headers = read('../deploy/nginx-security-headers.conf')
    const scripts = [...read('index.html').matchAll(/<script>([\s\S]*?)<\/script>/g)]
    expect(scripts.length).toBeGreaterThan(0)
    for (const [, code] of scripts) {
      const hash = createHash('sha256').update(code).digest('base64')
      expect(headers).toContain(`'sha256-${hash}'`)
    }
  })
})
