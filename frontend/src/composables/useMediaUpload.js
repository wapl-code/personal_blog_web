import { computed, ref } from 'vue'
import { errorMessage } from '../api/http.js'
import { uploadMedia } from '../api/media.js'

export const IMAGE_ACCEPT = 'image/jpeg,image/png,image/webp,image/gif'
export const MAX_IMAGE_BYTES = 8 * 1024 * 1024

const TYPES = IMAGE_ACCEPT.split(',')
const EXTENSIONS = /\.(jpe?g|png|webp|gif)$/i

/** 上传前就能判断的问题，没有问题时返回空字符串。 */
export function checkImageFile(file) {
  // 部分系统不提供文件类型，这时看扩展名；最终仍由服务器检查内容。
  const typeOk = file.type ? TYPES.includes(file.type) : EXTENSIONS.test(file.name)
  if (!typeOk) return '只支持 JPG、PNG、WebP、GIF 图片'
  if (!file.size) return '文件是空的'
  if (file.size > MAX_IMAGE_BYTES) return '超过 8 MB，请压缩后再传'
  return ''
}

/** 逐张上传图片。单张失败不影响其余图片，失败的文件可以单独重试。 */
export function useMediaUpload() {
  const uploading = ref(false)
  const total = ref(0)
  const finished = ref(0)
  const uploaded = ref([])
  const failures = ref([])

  const message = computed(() => {
    if (uploading.value) {
      const current = Math.min(finished.value + 1, total.value)
      return `正在上传第 ${current} / ${total.value} 张……`
    }
    return uploaded.value.length ? `已上传 ${uploaded.value.length} 张图片` : ''
  })
  const canRetry = computed(() => failures.value.some((item) => item.retryable))

  function reset() {
    if (uploading.value) return
    uploaded.value = []
    failures.value = []
  }

  async function run(files) {
    uploading.value = true
    total.value = files.length
    finished.value = 0
    uploaded.value = []
    try {
      for (const file of files) {
        let reason = checkImageFile(file)
        const retryable = !reason
        if (!reason) {
          try {
            const media = await uploadMedia(file)
            uploaded.value = [...uploaded.value, media]
          } catch (exception) {
            // 登录已过期，剩下的图片也不会成功，由全局处理跳转登录页。
            if (exception?.status === 401) break
            reason = errorMessage(exception, '上传失败，请稍后再试')
          }
        }
        if (reason) {
          failures.value = [...failures.value, { file, name: file.name, reason, retryable }]
        }
        finished.value += 1
      }
    } finally {
      uploading.value = false
    }
    return uploaded.value
  }

  /** 返回本次成功上传的图片。 */
  async function upload(files) {
    const list = Array.from(files || [])
    if (uploading.value || !list.length) return []
    failures.value = []
    return run(list)
  }

  /** 只重试上传过程中失败的文件；类型或大小不符的重试也不会成功。 */
  async function retry() {
    const pending = failures.value.filter((item) => item.retryable)
    if (uploading.value || !pending.length) return []
    failures.value = failures.value.filter((item) => !item.retryable)
    return run(pending.map((item) => item.file))
  }

  return { uploading, message, failures, canRetry, upload, retry, reset }
}
