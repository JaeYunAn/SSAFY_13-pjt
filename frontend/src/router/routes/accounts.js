export default [
  {
    path: '/signup',
    name: 'signup',
    component: () => import('@/views/accounts/SignupView.vue'),
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/accounts/LoginView.vue'),
  },
  {
    path: '/profile',
    name: 'profile',
    component: () => import('@/views/accounts/ProfileView.vue'),
    meta: { requiresAuth: true },
  },
]
