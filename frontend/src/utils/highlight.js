import DOMPurify from 'dompurify'

// 每种语言单独成块，只有文章里真的出现时才下载。requires 是它内嵌的其他语言。
const LANGUAGES = {
  bash: {
    label: 'Shell',
    aliases: ['sh', 'shell', 'zsh', 'console'],
    load: () => import('highlight.js/lib/languages/bash')
  },
  c: {
    label: 'C',
    aliases: ['h'],
    load: () => import('highlight.js/lib/languages/c')
  },
  cpp: {
    label: 'C++',
    aliases: ['c++', 'cc', 'cxx', 'hpp'],
    load: () => import('highlight.js/lib/languages/cpp')
  },
  csharp: {
    label: 'C#',
    aliases: ['cs', 'c#'],
    load: () => import('highlight.js/lib/languages/csharp')
  },
  css: {
    label: 'CSS',
    aliases: [],
    load: () => import('highlight.js/lib/languages/css')
  },
  diff: {
    label: 'Diff',
    aliases: ['patch'],
    load: () => import('highlight.js/lib/languages/diff')
  },
  dockerfile: {
    label: 'Dockerfile',
    aliases: ['docker'],
    requires: ['bash'],
    load: () => import('highlight.js/lib/languages/dockerfile')
  },
  go: {
    label: 'Go',
    aliases: ['golang'],
    load: () => import('highlight.js/lib/languages/go')
  },
  ini: {
    label: 'INI',
    aliases: ['toml', 'conf', 'env'],
    load: () => import('highlight.js/lib/languages/ini')
  },
  java: {
    label: 'Java',
    aliases: [],
    load: () => import('highlight.js/lib/languages/java')
  },
  javascript: {
    label: 'JavaScript',
    aliases: ['js', 'jsx', 'mjs', 'cjs'],
    load: () => import('highlight.js/lib/languages/javascript')
  },
  json: {
    label: 'JSON',
    aliases: ['jsonc', 'json5'],
    load: () => import('highlight.js/lib/languages/json')
  },
  markdown: {
    label: 'Markdown',
    aliases: ['md'],
    load: () => import('highlight.js/lib/languages/markdown')
  },
  nginx: {
    label: 'Nginx',
    aliases: ['nginxconf'],
    load: () => import('highlight.js/lib/languages/nginx')
  },
  powershell: {
    label: 'PowerShell',
    aliases: ['ps1', 'pwsh', 'ps'],
    load: () => import('highlight.js/lib/languages/powershell')
  },
  python: {
    label: 'Python',
    aliases: ['py', 'python3'],
    load: () => import('highlight.js/lib/languages/python')
  },
  rust: {
    label: 'Rust',
    aliases: ['rs'],
    load: () => import('highlight.js/lib/languages/rust')
  },
  sql: {
    label: 'SQL',
    aliases: ['postgresql', 'postgres', 'pgsql', 'mysql', 'sqlite'],
    load: () => import('highlight.js/lib/languages/sql')
  },
  typescript: {
    label: 'TypeScript',
    aliases: ['ts', 'tsx'],
    load: () => import('highlight.js/lib/languages/typescript')
  },
  xml: {
    label: 'HTML',
    aliases: ['html', 'vue', 'svg', 'xhtml'],
    requires: ['javascript', 'css'],
    load: () => import('highlight.js/lib/languages/xml')
  },
  yaml: {
    label: 'YAML',
    aliases: ['yml'],
    load: () => import('highlight.js/lib/languages/yaml')
  }
}

// 与语言名显示不同的常见别名。
const ALIAS_LABELS = {
  jsx: 'JSX',
  tsx: 'TSX',
  vue: 'Vue',
  svg: 'SVG',
  xml: 'XML',
  toml: 'TOML',
  postgresql: 'PostgreSQL',
  mysql: 'MySQL'
}

const NAMES = new Map(
  Object.entries(LANGUAGES).flatMap(([name, { aliases }]) =>
    [name, ...aliases].map((key) => [key, name])
  )
)

// 特别长的代码保持纯文本，避免卡住页面。
const MAX_CODE_LENGTH = 40000

/** 代码块标题栏显示的语言名；不认识的语言原样显示，没有标注时显示“代码”。 */
export function languageLabel(name) {
  const text = String(name || '').trim()
  if (!text) return '代码'
  const key = text.toLowerCase()
  const alias = Object.hasOwn(ALIAS_LABELS, key) ? ALIAS_LABELS[key] : ''
  return alias || LANGUAGES[NAMES.get(key)]?.label || text.slice(0, 24)
}

async function loadLanguage(name) {
  const { load, requires = [] } = LANGUAGES[name]
  const [{ default: hljs }, { default: definition }] = await Promise.all([
    import('highlight.js/lib/core'),
    load(),
    ...requires.map(loadLanguage)
  ])
  if (!hljs.getLanguage(name)) hljs.registerLanguage(name, definition)
  return hljs
}

function languageOf(code) {
  const className = [...code.classList].find((item) => item.startsWith('language-'))
  return NAMES.get((className || '').slice('language-'.length).toLowerCase())
}

/**
 * 给容器里的代码块上色。没有可识别的代码块时不会下载任何东西；
 * 下载失败时保留纯文本，不影响阅读。
 */
export async function highlightCodeBlocks(root) {
  const blocks = [...root.querySelectorAll('pre > code[class*="language-"]')]
  await Promise.all(
    blocks.map(async (code) => {
      const language = languageOf(code)
      const source = code.textContent
      if (!language || code.dataset.highlighted || source.length > MAX_CODE_LENGTH) {
        return
      }
      try {
        const hljs = await loadLanguage(language)
        const { value } = hljs.highlight(source, { language, ignoreIllegals: true })
        code.innerHTML = DOMPurify.sanitize(value, {
          ALLOWED_TAGS: ['span'],
          ALLOWED_ATTR: ['class']
        })
        code.dataset.highlighted = 'true'
      } catch {
        // 保留未上色的代码。
      }
    })
  )
}
