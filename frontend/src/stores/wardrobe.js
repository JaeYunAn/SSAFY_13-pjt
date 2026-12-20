import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { useAuthStore } from './auth'
import client from '@/api/client'
import { badgesFor } from '@/views/accounts/badges'
import { validOutfit } from '@/views/accounts/rewards'

export const useWardrobe = defineStore('wardrobe', () => {
  const auth = useAuthStore()
  const badges = ref([]),
    outfit = ref({}),
    loading = ref(false),
    failed = ref(false)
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
      badges.value = badgesFor(data, data.user_id)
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
      if (session === current) loading.value = false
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
      key = ''
      badges.value = []
      outfit.value = {}
      loading.value = false
      failed.value = false
      if (auth.isLoggedIn) load()
    },
    { immediate: true, flush: 'sync' },
  )
  return { badges, outfit, loading, failed, load, save }
})
