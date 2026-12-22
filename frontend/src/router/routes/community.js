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
  // 여행 코스는 커뮤니티 안의 한 칸이다.
  {
    path: '/community/courses',
    name: 'courses',
    component: () => import('@/views/courses/CourseListView.vue'),
  },
  {
    path: '/community/courses/:id',
    name: 'course-detail',
    component: () => import('@/views/courses/CourseDetailView.vue'),
  },
  {
    path: '/community/:id',
    name: 'post-detail',
    component: () => import('@/views/community/PostDetailView.vue'),
  },
]
