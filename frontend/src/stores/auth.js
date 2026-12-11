import { ref, computed } from 'vue'
import { defineStore } from 'pinia'

// 로그인 토큰(JWT)을 보관한다. 새로고침해도 로그인이 풀리지 않게 localStorage에도 저장한다.
export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref(localStorage.getItem('accessToken') ?? '')
  const refreshToken = ref(localStorage.getItem('refreshToken') ?? '')
  const isLoggedIn = computed(() => accessToken.value !== '')

  function setTokens({ access, refresh }) {
    accessToken.value = access
    localStorage.setItem('accessToken', access)
    // 토큰 재발급 응답에는 access만 들어 있다.
    if (refresh) {
      refreshToken.value = refresh
      localStorage.setItem('refreshToken', refresh)
    }
  }

  function clearTokens() {
    accessToken.value = ''
    refreshToken.value = ''
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
  }

  return { accessToken, refreshToken, isLoggedIn, setTokens, clearTokens }
})
