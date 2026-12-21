export default [
  {
    path: '/trips',
    name: 'trips',
    component: () => import('@/views/trips/TripListView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/trips/new',
    name: 'trip-new',
    component: () => import('@/views/trips/TripNewView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/trips/:id/recommend',
    name: 'trip-recommend',
    component: () => import('@/views/trips/TripRecommendView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/trips/:id/lodging',
    name: 'trip-lodging',
    component: () => import('@/views/trips/TripLodgingView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/trips/:id/schedule',
    name: 'trip-schedule',
    component: () => import('@/views/trips/TripScheduleView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/trips/:id/votes',
    name: 'trip-votes',
    component: () => import('@/views/trips/TripVotesView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/votes/:token',
    name: 'vote-board',
    component: () => import('@/views/trips/VoteView.vue'),
    meta: { requiresAuth: true },
  },
]
