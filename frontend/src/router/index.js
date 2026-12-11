import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import accountRoutes from './routes/accounts'
import communityRoutes from './routes/community'
import courseRoutes from './routes/courses'
import placeRoutes from './routes/places'
import tripRoutes from './routes/trips'

// 새 페이지는 routes 폴더의 기능별 파일에 추가한다.
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
    },
    ...accountRoutes,
    ...placeRoutes,
    ...tripRoutes,
    ...courseRoutes,
    ...communityRoutes,
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
    },
  ],
})

// 로그인이 필요한 페이지는 로그인 화면으로 보내고, 보던 주소를 기억한다.
router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
})

export default router
