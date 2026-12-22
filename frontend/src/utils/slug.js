export function slugifyText(value) {
  return value
    .toLowerCase()
    .trim()
    .replace(/[\s_]+/g, '-')
    .replace(/[^\p{L}\p{N}-]/gu, '')
    .replace(/-+/g, '-')
    .slice(0, 200)
    .replace(/^-+|-+$/g, '')
}
