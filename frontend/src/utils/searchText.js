// 规则与后端 services/posts.py 的 _search 一致：按空格分词，不分大小写，每个词都要出现。

export function searchTerms(query) {
  return String(query || '').split(/\s+/).filter(Boolean)
}

export function matchesAll(terms, ...texts) {
  const lowered = texts.map((text) => String(text || '').toLowerCase())
  return terms.every((term) => lowered.some((text) => text.includes(term.toLowerCase())))
}

/** 把文字切成 [{ text, hit }]，hit 是命中的部分；由模板逐段显示，不需要 v-html。 */
export function splitHits(text, terms) {
  const value = String(text || '')
  if (!terms.length) return [{ text: value, hit: false }]
  // 长词在前，“前端”和“前端工程”同时搜索时标出更完整的那个。
  const pattern = [...terms]
    .sort((a, b) => b.length - a.length)
    .map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
    .join('|')
  return value
    .split(new RegExp(`(${pattern})`, 'gi'))
    .map((part, index) => ({ text: part, hit: index % 2 === 1 }))
    .filter((part) => part.text)
}
