import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'

const markdown = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true
})

export function renderMarkdown(source) {
  if (!source) return ''
  return DOMPurify.sanitize(markdown.render(source))
}
