import { afterEach, describe, expect, it, vi } from 'vitest'
import { cardSpans } from '../../src/utils/cardGrid.js'
import { renderMarkdownWithToc } from '../../src/utils/markdown.js'
import { isPlainClick, readPreview, rememberPreview } from '../../src/utils/preview.js'

const COLUMNS = { third: 2, half: 3, full: 6 }

/** 按 6 列依次排开，返回每行占用的列数。 */
function rows(classes, pattern) {
  const result = []
  let used = 0
  for (const name of classes) {
    const size = COLUMNS[pattern.exec(name)[1]]
    if (used + size > 6) {
      result.push(used)
      used = 0
    }
    used += size
  }
  if (used) result.push(used)
  return result
}

describe('cardSpans', () => {
  it('任意数量的卡片都能排满每一行', () => {
    for (const featured of [false, true]) {
      for (let count = 1; count <= 12; count += 1) {
        const classes = cardSpans(count, { featured })
        expect(classes).toHaveLength(count)
        expect(rows(classes, /span-(\w+)/).every((used) => used === 6)).toBe(true)
        expect(rows(classes, /md-(\w+)/).every((used) => used === 6)).toBe(true)
      }
    }
    expect(cardSpans(0)).toEqual([])
  })
})

describe('preview', () => {
  afterEach(() => vi.useRealTimers())

  it('只返回最近一次点击的同类、同地址内容，并会过期', () => {
    vi.useFakeTimers()
    const post = { slug: 'a', title: 'A' }
    rememberPreview('post', post)
    expect(readPreview('post', 'a')).toMatchObject(post)
    expect(readPreview('post', 'b')).toBeNull()
    expect(readPreview('project', 'a')).toBeNull()
    vi.advanceTimersByTime(11000)
    expect(readPreview('post', 'a')).toBeNull()
  })

  it('带修饰键的点击不算离开当前页', () => {
    expect(isPlainClick(new MouseEvent('click'))).toBe(true)
    expect(isPlainClick(new MouseEvent('click', { ctrlKey: true }))).toBe(false)
    expect(isPlainClick(new MouseEvent('click', { button: 1 }))).toBe(false)
  })
})

describe('renderMarkdownWithToc', () => {
  it('移除脚本和危险链接', () => {
    const { html } = renderMarkdownWithToc(
      '<img src=x onerror=alert(1)>\n\n[x](javascript:alert(1))\n\n<script>alert(1)</script>'
    )
    const box = document.createElement('div')
    box.innerHTML = html
    expect(box.querySelector('script, img, [onerror], a[href^="javascript"]')).toBeNull()
  })
})
