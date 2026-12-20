export default [
  {
    path: '/community',
    name: 'community',
    component: () => import('@/views/community/PostListView.vue'),
  },
  {
    path: '/community/new',
    name: 'post-new',
    component: () => import('@/views/community/PostNewView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/community/:id/edit',
    name: 'post-edit',
    component: () => import('@/views/community/PostNewView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/community/:id',
    name: 'post-detail',
    component: () => import('@/views/community/PostDetailView.vue'),
  },
]
