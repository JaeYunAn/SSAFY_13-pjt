import { fileURLToPath, URL } from 'node:url'

import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

const root = fileURLToPath(new URL('.', import.meta.url))

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // npm run share: 같은 네트워크의 다른 컴퓨터에서도 열 수 있게 한다. 그 컴퓨터에서는 이 컴퓨터의
  // Django(127.0.0.1)에 바로 갈 수 없으므로, API도 화면과 같은 주소로 받아 Django에 넘긴다.
  const share = mode === 'share'
  const api = loadEnv(mode, root).VITE_API_BASE_URL || 'http://127.0.0.1:8000'

  return {
    plugins: [vue(), !share && vueDevTools()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    ...(share && {
      server: { proxy: { '/api': api } },
      define: { 'import.meta.env.VITE_API_BASE_URL': '""' },
    }),
  }
})
