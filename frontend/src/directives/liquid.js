// 液态玻璃：用位移贴图让背景在边缘弯折，像透过一块有厚度的玻璃。
// 只有 Chromium 支持在 backdrop-filter 里引用 SVG 滤镜，其他浏览器显示普通雾面玻璃。
const SUPPORTED =
  typeof navigator !== 'undefined' &&
  Boolean(navigator.userAgentData?.brands?.some(({ brand }) => brand === 'Chromium'))

const NS = 'http://www.w3.org/2000/svg'
let host = null
let count = 0

function create(name, attributes = {}) {
  const node = document.createElementNS(NS, name)
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value)
  return node
}

function getHost() {
  if (!host) {
    host = create('svg', { width: 0, height: 0, 'aria-hidden': 'true' })
    host.style.position = 'absolute'
    document.body.append(host)
  }
  return host
}

/** 红色通道控制水平位移，蓝色通道控制垂直位移；中间是不位移的灰色，只有边缘弯折。 */
function displacementMap(width, height, radius, edge) {
  const innerWidth = Math.max(0, width - edge * 2)
  const innerHeight = Math.max(0, height - edge * 2)
  const svg = `<svg xmlns="${NS}" viewBox="0 0 ${width} ${height}">
<defs>
<linearGradient id="x"><stop stop-color="#000"/><stop offset="1" stop-color="#f00"/></linearGradient>
<linearGradient id="y" x2="0" y2="1"><stop stop-color="#000"/><stop offset="1" stop-color="#00f"/></linearGradient>
</defs>
<rect width="${width}" height="${height}" fill="url(#x)"/>
<rect width="${width}" height="${height}" fill="url(#y)" style="mix-blend-mode:screen"/>
<rect x="${edge}" y="${edge}" width="${innerWidth}" height="${innerHeight}" rx="${Math.max(1, radius - edge / 2)}" fill="rgb(128,0,128)" style="filter:blur(${edge / 2}px)"/>
</svg>`
  return `data:image/svg+xml,${encodeURIComponent(svg)}`
}

/**
 * v-liquid 或 v-liquid="{ edge: 边缘宽度, strength: 弯折程度 }"，元素同时加 class="liquid"。
 * 只用于小控件和少量重点面板：面积越大越耗显卡。
 */
export const liquid = {
  mounted(el, { value }) {
    if (!SUPPORTED || typeof ResizeObserver === 'undefined') return
    const { edge = 14, strength = 70 } = value || {}
    const id = `liquid-${(count += 1)}`
    const filter = create('filter', {
      id,
      x: 0,
      y: 0,
      width: '100%',
      height: '100%',
      'color-interpolation-filters': 'sRGB'
    })
    const image = create('feImage', { x: 0, y: 0, result: 'map', preserveAspectRatio: 'none' })
    const displace = create('feDisplacementMap', {
      in: 'SourceGraphic',
      in2: 'map',
      scale: -strength,
      xChannelSelector: 'R',
      yChannelSelector: 'B'
    })
    filter.append(image, displace)
    getHost().append(filter)

    // 贴图要和元素一样大，尺寸变化时重新生成。
    const observer = new ResizeObserver(() => {
      const { offsetWidth: width, offsetHeight: height } = el
      if (!width || !height) return
      const corner = parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0
      const radius = Math.min(corner, height / 2)
      image.setAttribute('width', width)
      image.setAttribute('height', height)
      image.setAttribute('href', displacementMap(width, height, radius, Math.min(edge, height / 3)))
      el.style.setProperty('--liquid-refraction', `url(#${id})`)
    })
    observer.observe(el)
    el.__removeLiquid = () => {
      observer.disconnect()
      filter.remove()
    }
  },
  beforeUnmount(el) {
    el.__removeLiquid?.()
    delete el.__removeLiquid
  }
}
