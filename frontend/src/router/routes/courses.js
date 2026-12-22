// 예전 여행 코스 주소. 이제 커뮤니티 안(/community/courses)에 있으므로 새 주소로 넘긴다.
export default [
  {
    path: '/courses',
    redirect: (to) => ({ name: 'courses', query: to.query, hash: to.hash }),
  },
  {
    path: '/courses/:id',
    redirect: (to) => ({
      name: 'course-detail',
      params: { id: to.params.id },
      query: to.query,
      hash: to.hash,
    }),
  },
]
