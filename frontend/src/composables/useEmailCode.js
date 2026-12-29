import { computed, onBeforeUnmount, ref, watch } from 'vue'

const RESEND_SECONDS = 60

function waitText(seconds) {
  return seconds > 90 ? `${Math.ceil(seconds / 60)} 分钟后重发` : `${seconds}s 后重发`
}

/**
 * 发送邮箱验证码与重发倒计时。被限流时按服务器给出的时间倒计时。
 * 传入 email（ref）后，换一个邮箱会解除上一个邮箱的限流等待。
 */
export function useEmailCode(sendCode, { email } = {}) {
  const sending = ref(false)
  const sent = ref(false)
  const countdown = ref(0)
  const error = ref('')
  const buttonText = computed(() => {
    if (sending.value) return '发送中…'
    if (countdown.value > 0) return waitText(countdown.value)
    return sent.value ? '重新发送' : '获取验证码'
  })
  let timer = null
  let limitedEmail = null

  function stopTimer() {
    clearInterval(timer)
    timer = null
    countdown.value = 0
    limitedEmail = null
  }

  // 按截止时间计算，标签页在后台被降频时也不会走慢。
  function startCountdown(seconds) {
    stopTimer()
    const deadline = Date.now() + seconds * 1000
    countdown.value = seconds
    timer = setInterval(() => {
      const left = Math.ceil((deadline - Date.now()) / 1000)
      if (left > 0) countdown.value = left
      else stopTimer()
    }, 1000)
  }

  async function send(address) {
    if (sending.value || countdown.value > 0) return false
    error.value = ''
    sending.value = true
    try {
      await sendCode(address)
      sent.value = true
      startCountdown(RESEND_SECONDS)
      return true
    } catch (exception) {
      error.value = exception?.message || '验证码发送失败，请稍后再试'
      if (exception?.status === 429 && exception.retryAfter > 0) {
        startCountdown(exception.retryAfter)
        limitedEmail = address
      }
      return false
    } finally {
      sending.value = false
    }
  }

  if (email) {
    watch(email, (value) => {
      if (limitedEmail === null || value === limitedEmail) return
      stopTimer()
      error.value = ''
    })
  }

  onBeforeUnmount(stopTimer)

  return { sending, sent, countdown, error, buttonText, send }
}
