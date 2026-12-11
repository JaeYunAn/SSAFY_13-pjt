export default [
  {
    path: '/courses',
    name: 'courses',
    component: () => import('@/views/courses/CourseListView.vue'),
  },
  {
    path: '/courses/:id',
    name: 'course-detail',
    component: () => import('@/views/courses/CourseDetailView.vue'),
  },
]
