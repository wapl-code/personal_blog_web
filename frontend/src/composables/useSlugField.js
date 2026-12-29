import { computed, watch } from 'vue'
import { slugifyText } from '../utils/slug.js'

const SLUG_PATTERN = /^[\p{L}\p{N}_-]+$/u
const CHINESE_PATTERN = /\p{Script=Han}/u

/**
 * 文章和项目的地址字段。
 *
 * - form：包含 title 和 slug 的响应式对象。
 * - record：返回最近一次保存的内容，新建时为 null。
 * - base：公开地址前缀，例如 '/posts/'。
 *
 * 新建时地址跟随标题生成，手动改过之后不再覆盖；已有内容的地址不会自动变化。
 */
export function useSlugField({ form, record, base }) {
  const normalized = computed(() => form.slug.trim().toLowerCase())

  watch(
    () => form.title,
    (title, previous) => {
      if (record()) return
      if (form.slug && form.slug !== slugifyText(previous)) return
      form.slug = slugifyText(title)
    }
  )

  const publicPath = computed(() =>
    normalized.value ? `${base}${normalized.value}` : ''
  )
  const hasChinese = computed(() => CHINESE_PATTERN.test(normalized.value))

  /** 已公开的内容改了地址时返回会失效的旧地址，否则返回空字符串。 */
  const brokenPath = computed(() => {
    const saved = record()
    if (saved?.status !== 'published' || saved.slug === normalized.value) return ''
    return `${base}${saved.slug}`
  })

  function validate() {
    if (!normalized.value) return '请输入地址。'
    if (!SLUG_PATTERN.test(normalized.value)) {
      return '地址只能包含文字、数字、连字符和下划线。'
    }
    return ''
  }

  function confirmChange() {
    if (!brokenPath.value) return true
    return window.confirm(
      `地址改变后，已经分享出去的 ${brokenPath.value} 将无法打开。确定修改吗？`
    )
  }

  return { normalized, publicPath, hasChinese, brokenPath, validate, confirmChange }
}
