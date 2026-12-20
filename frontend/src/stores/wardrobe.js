import { defineStore } from 'pinia'
import { ref, shallowRef, watch } from 'vue'
import { useAuthStore } from './auth'
import client from '@/api/client'
import { badgesFor } from '@/views/accounts/badges'
import { validOutfit, updateQueue } from '@/views/accounts/rewards'

export const useWardrobe = defineStore('wardrobe', () => {
  const auth = useAuthStore()
  const badges = ref([]),
    outfit = ref({}),
    loading = ref(false),
    failed = ref(false)
  const queue = ref([])
  const dialog = shallowRef(null)
  let pending = false
  function refresh() {
    if (loading.value) pending = true
    else load()
  }
  let key = ''
  let session = 0
  async function load() {
    if (!auth.isLoggedIn || loading.value) return
    const current = session
    loading.value = true
    failed.value = false
    try {
      const { data } = await client.get('/accounts/me/achievements/')
      if (session !== current) return
      const updated = badgesFor(data, data.user_id)
      queue.value = updateQueue(queue.value, badges.value, updated)
      badges.value = updated
      key = 'pumja:outfit:v1:' + data.user_id
      let saved
      try {
        saved = JSON.parse(localStorage.getItem(key))
      } catch {
        saved = outfit.value
      }
      outfit.value = validOutfit(badges.value, saved)
    } catch {
      if (session === current) failed.value = true
    } finally {
      if (session === current) {
        loading.value = false
        if (pending) {
          pending = false
          load()
        }
      }
    }
  }
  function save(selected) {
    if (!key) return false
    const valid = validOutfit(badges.value, selected)
    try {
      localStorage.setItem(key, JSON.stringify(valid))
    } catch {
      return false
    }
    outfit.value = valid
    return true
  }
  watch(
    () => auth.refreshToken,
    () => {
      session++
      pending = false
      queue.value = []
      key = ''
      badges.value = []
      outfit.value = {}
      loading.value = false
      failed.value = false
      if (auth.isLoggedIn) load()
    },
    { immediate: true, flush: 'sync' },
  )
  return { queue, dialog, refresh, badges, outfit, loading, failed, load, save }
})
