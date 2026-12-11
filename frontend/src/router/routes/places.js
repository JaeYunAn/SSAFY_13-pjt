export default [
  {
    path: '/places',
    name: 'places',
    component: () => import('@/views/places/PlaceListView.vue'),
  },
  {
    path: '/places/:id',
    name: 'place-detail',
    component: () => import('@/views/places/PlaceDetailView.vue'),
  },
  {
    path: '/likes',
    name: 'likes',
    component: () => import('@/views/places/LikeListView.vue'),
    meta: { requiresAuth: true },
  },
]
