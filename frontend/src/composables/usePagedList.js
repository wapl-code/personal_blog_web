import { computed, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorMessage } from '../api/http.js'

function parsePage(value) {
  const page = Number(Array.isArray(value) ? value[0] : value)
  return Number.isInteger(page) && page > 0 ? page : 1
}

function firstText(value) {
  const text = Array.isArray(value) ? value[0] : value
  return typeof text === 'string' ? text : ''
}

/**
 * 分页列表：处理加载、重试、翻页、删除后回退，并丢弃过期响应。
 *
 * fetchPage({ page, page_size, ...filters }) 需要返回 { items, total }。
 * - filterKeys：同步到 URL 的筛选项，例如 ['q', 'tag']。
 * - urlState：默认把页码放进 URL，刷新、返回和分享都能回到同一页；
 *   一个页面里的次要列表应传 false，只在内存中保存页码。
 */
export function usePagedList(
  fetchPage,
  {
    pageSize = 10,
    fallbackError = '加载失败，请稍后再试',
    filterKeys = [],
    urlState = true
  } = {}
) {
  const route = urlState ? useRoute() : null
  const router = urlState ? useRouter() : null
  const ownRouteName = route?.name
  const localPage = ref(1)
  const localFilters = ref({})

  const items = shallowRef([])
  const total = ref(0)
  const loading = ref(true)
  const loaded = ref(false)
  const error = ref('')
  let requestId = 0

  const page = computed(() =>
    urlState ? parsePage(route.query.page) : localPage.value
  )
  const filters = computed(() =>
    Object.fromEntries(
      filterKeys.map((key) => [
        key,
        urlState ? firstText(route.query[key]) : localFilters.value[key] || ''
      ])
    )
  )
  const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

  function navigate(nextPage, nextFilters, { replace = false } = {}) {
    if (!urlState) {
      localPage.value = nextPage
      localFilters.value = nextFilters
      return Promise.resolve()
    }
    const query = { ...route.query, ...nextFilters, page: String(nextPage) }
    if (nextPage === 1) delete query.page
    for (const key of filterKeys) if (!query[key]) delete query[key]
    const target = { query, hash: route.hash }
    return replace ? router.replace(target) : router.push(target)
  }

  /** silent 为 true 时保留现有列表，不切换到加载状态。 */
  async function reload({ silent = false } = {}) {
    requestId += 1
    const current = requestId
    if (!silent) loading.value = true
    error.value = ''
    try {
      const data = await fetchPage({
        page: page.value,
        page_size: pageSize,
        ...filters.value
      })
      if (current !== requestId) return
      total.value = data.total
      if (!data.items.length && page.value > totalPages.value) {
        // 最后一页被删空或地址里的页码过大：退到最后一页，由监听器重新加载。
        await navigate(totalPages.value, filters.value, { replace: true })
        return
      }
      items.value = data.items
      loaded.value = true
    } catch (exception) {
      if (current !== requestId) return
      error.value = errorMessage(exception, fallbackError)
    } finally {
      if (current === requestId) loading.value = false
    }
  }

  function goToPage(nextPage) {
    if (nextPage < 1 || nextPage > totalPages.value || nextPage === page.value) return
    navigate(nextPage, filters.value)
  }

  /** 修改筛选条件并回到第一页。输入框联动时用 replace，避免历史记录堆积。 */
  function setFilters(changes, options) {
    return navigate(1, { ...filters.value, ...changes }, options)
  }

  watch(
    () => JSON.stringify([page.value, filters.value]),
    () => {
      // 离开页面的瞬间 route 已经变化，不要替下一个页面发请求。
      if (urlState && route.name !== ownRouteName) return
      reload()
    },
    { immediate: true }
  )

  return {
    items,
    total,
    page,
    totalPages,
    filters,
    loading,
    loaded,
    error,
    reload,
    goToPage,
    setFilters
  }
}
