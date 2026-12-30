import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'
import { languageLabel } from './highlight.js'
import { mediaUrl } from './media.js'

const markdown = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true
})
const { escapeHtml, unescapeAll } = markdown.utils

function plainText(inlineToken) {
  return (inlineToken.children || [])
    .map((token) => {
      if (token.type === 'softbreak' || token.type === 'hardbreak') return ' '
      return ['text', 'code_inline', 'image'].includes(token.type) ? token.content : ''
    })
    .join('')
    .trim()
}

function slugify(text) {
  return (
    text
      .toLowerCase()
      .replace(/\s+/g, '-')
      .replace(/[^\p{L}\p{N}_-]/gu, '') || 'section'
  )
}

// 标题统一加 h- 前缀：DOMPurify 会移除与 document 属性同名的 id（例如 title、body）。
markdown.core.ruler.push('heading_ids', (state) => {
  const used = new Set()
  state.env.headings = []
  state.tokens.forEach((token, index) => {
    if (token.type !== 'heading_open') return
    const text = plainText(state.tokens[index + 1])
    const base = `h-${slugify(text)}`
    let id = base
    for (let number = 2; used.has(id); number += 1) id = `${base}-${number}`
    used.add(id)
    token.attrSet('id', id)
    state.env.headings.push({ id, text, level: Number(token.tag.slice(1)) })
  })
})

function isOffsite(href) {
  try {
    const url = new URL(href, window.location.href)
    return /^https?:$/.test(url.protocol) && url.origin !== window.location.origin
  } catch {
    return false
  }
}

// 站外链接在新标签页打开，避免中断站内播放的音乐。
markdown.renderer.rules.link_open = (tokens, index, options, env, self) => {
  const token = tokens[index]
  if (isOffsite(token.attrGet('href'))) {
    token.attrSet('target', '_blank')
    token.attrSet('rel', 'noopener noreferrer')
  }
  return self.renderToken(tokens, index, options)
}

const renderImage = markdown.renderer.rules.image
markdown.renderer.rules.image = (tokens, index, options, env, self) => {
  const token = tokens[index]
  const src = token.attrGet('src')
  // 图库原图可能有几千像素宽，正文里用缩小后的版本；点开大图时再加载更清楚的。
  if (/^\/api\/media\/\d+$/.test(src)) {
    token.attrSet('src', mediaUrl(src, window.innerWidth <= 900 ? 1000 : 1600))
  }
  token.attrSet('loading', 'lazy')
  token.attrSet('decoding', 'async')
  return renderImage(tokens, index, options, env, self)
}

// 宽表格在自己的容器里横向滚动，不挤压单元格。
markdown.renderer.rules.table_open = () => '<div class="table-scroll"><table>\n'
markdown.renderer.rules.table_close = () => '</table></div>\n'

function renderCode(source, language, env) {
  const className = language ? ` class="language-${escapeHtml(language)}"` : ''
  const copyButton = env.copyButtons
    ? '<button type="button" class="code-copy">复制</button>'
    : ''
  return (
    '<div class="code-block"><div class="code-head">' +
    `<span>${escapeHtml(languageLabel(language))}</span>${copyButton}</div>` +
    `<pre><code${className}>${escapeHtml(source)}</code></pre></div>\n`
  )
}

markdown.renderer.rules.fence = (tokens, index, options, env) => {
  const [language] = unescapeAll(tokens[index].info).trim().split(/\s+/)
  return renderCode(tokens[index].content, language, env)
}
markdown.renderer.rules.code_block = (tokens, index, options, env) =>
  renderCode(tokens[index].content, '', env)

function render(source, env) {
  return DOMPurify.sanitize(markdown.render(source, env), { ADD_ATTR: ['target'] })
}

/** 目录取前三级标题；全文只有一个一级标题时把它当作文章标题，不列入目录。 */
function buildToc(headings) {
  const topCount = headings.filter((heading) => heading.level === 1).length
  const listed = headings.filter(
    ({ level, text }) => text && level <= 3 && (level > 1 || topCount > 1)
  )
  const top = Math.min(...listed.map((heading) => heading.level))
  return listed.map(({ id, text, level }) => ({ id, text, depth: level - top }))
}

/** 渲染为已清洗的 HTML。代码复制按钮只在 ArticleBody 里有效，这里不输出。 */
export function renderMarkdown(source) {
  if (!source) return ''
  return render(source, {})
}

/** 供 ArticleBody 使用：html 带代码复制按钮，toc 为 [{ id, text, depth }]。 */
export function renderMarkdownWithToc(source) {
  if (!source) return { html: '', toc: [] }
  const env = { copyButtons: true }
  const html = render(source, env)
  return { html, toc: buildToc(env.headings) }
}
