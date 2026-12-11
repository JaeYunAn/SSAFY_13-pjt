import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

// 모든 API 호출에 사용한다. 예: client.get('/destinations/')
const client = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL}/api/v1`,
})

// 로그인했으면 토큰을 함께 보낸다.
client.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.isLoggedIn) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
  }
  return config
})

export default client
