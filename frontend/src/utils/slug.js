// 去掉标点之前先换掉有含义的符号，否则“C++ 入门”和“C# 入门”会得到同一个地址。
const SYMBOLS = [
  [/(^|[^a-z0-9])c\+\+/g, '$1cpp'],
  [/(^|[^a-z0-9])([a-z])#/g, '$1$2sharp'],
  [/[./\\]+/g, '-']
]

export function slugifyText(value) {
  let text = String(value ?? '').toLowerCase().trim()
  for (const [pattern, replacement] of SYMBOLS) {
    text = text.replace(pattern, replacement)
  }
  return text
    .replace(/[\s_]+/g, '-')
    .replace(/[^\p{L}\p{N}-]/gu, '')
    .replace(/-+/g, '-')
    .slice(0, 200)
    .replace(/^-+|-+$/g, '')
}
