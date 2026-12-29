/**
 * 卡片网格每张卡片的宽度类名，配合 styles/card-grid.css 使用。
 * 三列布局的最后一行不满时，把末尾几张放宽，不留孤零零的一张。
 */
export function cardSpans(count, { featured = false } = {}) {
  const rest = featured ? count - 1 : count
  const spans = []
  for (let index = 0; index < rest; index += 1) {
    const fromEnd = rest - index
    let wide = 'third'
    if (rest === 1) wide = 'full'
    else if (rest % 3 === 2 && fromEnd <= 2) wide = 'half'
    else if (rest % 3 === 1 && fromEnd <= 4) wide = 'half'
    const medium = rest % 2 === 1 && fromEnd === 1 ? 'full' : 'half'
    spans.push(`span-${wide} md-${medium}`)
  }
  return featured ? ['span-full md-full', ...spans] : spans
}
