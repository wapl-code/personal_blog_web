import { ref } from 'vue'
import { defineStore } from 'pinia'
import { listAdminGuestbook } from '../api/guestbook.js'

/** 待审核留言数，用于后台导航的提示。 */
export const usePendingStore = defineStore('pending', () => {
  const guestbook = ref(0)
  let requestId = 0

  function setGuestbook(count) {
    requestId += 1
    guestbook.value = Math.max(0, Number(count) || 0)
  }

  async function refresh() {
    requestId += 1
    const current = requestId
    try {
      const data = await listAdminGuestbook({ page_size: 1, status: 'pending' })
      if (current === requestId) guestbook.value = data.total
    } catch {
      // 只是导航上的提示，读取失败时保留原来的数字。
    }
  }

  return { guestbook, setGuestbook, refresh }
})
