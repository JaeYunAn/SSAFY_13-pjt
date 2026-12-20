import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import client from '@/api/client'
import { accountError } from '@/views/accounts/accountForm'
import './board.css'

export const categories = ['자유', '후기', '코스']
export { koreanDate } from './travel'
export async function allPages(url) {
  const rows = []
  for (let page = 1; ; page++) {
    const { data } = await client.get(url, { params: { page } })
    rows.push(...data.results)
    if (!data.next) return rows
  }
}

export function useResource(source, fetchData) {
  const data = ref(null),
    loading = ref(false),
    error = ref('')
  async function load(value, previous, cleanup) {
    let active = true
    cleanup(() => {
      active = false
    })
    loading.value = true
    error.value = ''
    data.value = null
    try {
      const result = await fetchData(value)
      if (active) data.value = result
    } catch (e) {
      if (active)
        error.value =
          e.response?.status === 404
            ? '찾을 수 없거나 공개가 중단되었습니다.'
            : accountError(e, '불러오지 못했습니다. 잠시 후 다시 시도해 주세요.')
    } finally {
      if (active) loading.value = false
    }
  }
  watch(source, load, { immediate: true })
  return { data, loading, error }
}

export function useList(url, keys) {
  const route = useRoute(),
    router = useRouter()
  const params = computed(() =>
    Object.fromEntries(
      [...keys, 'page']
        .filter((k) => typeof route.query[k] === 'string' && route.query[k])
        .map((k) => [k, route.query[k]]),
    ),
  )
  const state = useResource(params, async (params) => (await client.get(url, { params })).data)
  function change(values) {
    const query = { ...params.value, page: undefined, ...values }
    router.push({ query: Object.fromEntries(Object.entries(query).filter(([, v]) => v)) })
  }
  return { ...state, params, change }
}

export function useAction() {
  const pending = ref(false),
    message = ref('')
  async function run(action) {
    if (pending.value) return
    pending.value = true
    message.value = ''
    try {
      await action()
    } catch (e) {
      message.value = accountError(e, '요청을 처리하지 못했습니다. 다시 시도해 주세요.')
    } finally {
      pending.value = false
    }
  }
  return { pending, message, run }
}
