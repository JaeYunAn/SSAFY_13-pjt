import axios from 'axios'
import router from '@/router'
import { useAuthStore } from '@/stores/auth'
import { returnTo } from './returnTo'

// 모든 API 호출에 사용한다. 예: client.get('/destinations/')
const client = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL}/api/v1`,
})

const publicAccountRequests = new Set([
  '/accounts/signup/',
  '/accounts/login/',
  '/accounts/token/refresh/',
])
let renewal

// 로그인했으면 토큰을 함께 보낸다.
client.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.isLoggedIn && !config.skipSession && !publicAccountRequests.has(config.url)) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
    config.sessionRefresh = auth.refreshToken
  }
  return config
})

client.interceptors.response.use(undefined, async (error) => {
  const request = error.config
  if (error.response?.status !== 401 || request?.sessionRefresh === undefined || request.retried) {
    throw error
  }

  const auth = useAuthStore()
  const refresh = request.sessionRefresh
  if (!auth.isLoggedIn || auth.refreshToken !== refresh) throw error

  request.retried = true
  if (request.headers.Authorization === `Bearer ${auth.accessToken}`) {
    try {
      if (!refresh) throw error
      if (renewal?.refresh !== refresh) {
        const pending = { refresh }
        pending.promise = client.post('/accounts/token/refresh/', { refresh }).finally(() => {
          if (renewal === pending) renewal = undefined
        })
        renewal = pending
      }
      const { data } = await renewal.promise
      if (auth.refreshToken !== refresh) throw error
      auth.setTokens(data)
    } catch {
      if (auth.refreshToken === refresh && auth.isLoggedIn) {
        auth.clearTokens()
        const current = returnTo(router)
        if (current.name !== 'login') {
          await router.replace({ name: 'login', query: { redirect: current.fullPath } })
        }
      }
      throw error
    }
  }
  return client(request)
})

export default client
