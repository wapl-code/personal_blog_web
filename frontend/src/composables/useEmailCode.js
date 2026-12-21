import { onBeforeUnmount, ref } from 'vue'

export function useEmailCode(sendCode) {
  const sending = ref(false)
  const sent = ref(false)
  const countdown = ref(0)
  const error = ref('')
  let timer = null

  function stopTimer() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  async function send(email) {
    if (sending.value || countdown.value > 0) return false
    error.value = ''
    sending.value = true
    try {
      await sendCode(email)
      sent.value = true
      countdown.value = 60
      stopTimer()
      timer = setInterval(() => {
        countdown.value -= 1
        if (countdown.value <= 0) {
          countdown.value = 0
          stopTimer()
        }
      }, 1000)
      return true
    } catch (exception) {
      error.value = exception?.message || '验证码发送失败，请稍后再试'
      return false
    } finally {
      sending.value = false
    }
  }

  onBeforeUnmount(stopTimer)

  return { sending, sent, countdown, error, send }
}
